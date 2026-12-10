"""LiveKit token minting.

Each attempt gets its own room named `attempt-<attempt_id>`. The token is
scoped to that single room and expires at the interview time limit plus a
5-minute grace period, so a leaked token cannot be reused later or
elsewhere.
"""
from datetime import timedelta

from livekit import api

from config.settings import settings


def mint_candidate_token(attempt_id: str, candidate_email: str, time_limit_minutes: int) -> dict:
    room_name = f"attempt-{attempt_id}"
    token = (
        api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(f"candidate-{attempt_id}")
        .with_name(candidate_email)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=True,
            )
        )
        # Named agents only join when explicitly dispatched. Putting the
        # dispatch inside the candidate's token makes LiveKit send our
        # interviewer agent into the room the moment the candidate joins.
        .with_room_config(
            api.RoomConfiguration(
                agents=[api.RoomAgentDispatch(agent_name="hirepilot-interviewer")]
            )
        )
        .with_ttl(timedelta(minutes=time_limit_minutes + 5))
        .to_jwt()
    )
    return {"token": token, "url": settings.livekit_url, "room_name": room_name}


async def dispatch_agent(room_name: str) -> None:
    """Explicitly dispatch the interviewer agent into the room.

    The token's room config alone did not trigger a dispatch for the
    cloud-deployed agent (sessions stayed at 0), so the backend also
    creates the dispatch through the LiveKit server API. Raises on
    failure so the caller can roll the attempt back to `invited`.
    """
    lkapi = api.LiveKitAPI(
        settings.livekit_url, settings.livekit_api_key, settings.livekit_api_secret
    )
    try:
        await lkapi.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name="hirepilot-interviewer", room=room_name
            )
        )
    finally:
        await lkapi.aclose()
