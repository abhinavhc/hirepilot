"""Candidate-side controllers.

Security rules that matter here:
- Candidates are matched ONLY on their verified Clerk emails.
- A start attempt with the wrong email returns the same 404 as a
  nonexistent attempt (no information leak).
- The start gate is ONE atomic find_one_and_update, so two tabs can
  never start the same interview twice.
- Candidates never receive transcripts, scores or recruiter notes.
"""
from datetime import datetime, timezone

from fastapi import HTTPException

from config.database import get_db
from models import attempt_model, company_model, interview_model
from services import livekit_service
from utils.helpers import parse_object_id
from utils.serializers import attempt_candidate_view, company_view


async def my_attempts(user: dict) -> list[dict]:
    attempts = await attempt_model.list_attempts_for_emails(user["verified_emails"])
    views = []
    for attempt in attempts:
        view = attempt_candidate_view(attempt)
        interview = await interview_model.get_interview(attempt["interview_id"])
        if interview:
            view["interview_title"] = interview["title"]
            view["role"] = interview.get("role", "")
            company = await company_model.get_company(interview["company_id"])
            view["company_name"] = company["name"] if company else ""
        views.append(view)
    return views


async def public_info(attempt_id: str) -> dict:
    """Safe landing-page summary shown before sign-in. No questions,
    no scores, nothing sensitive."""
    attempt = await attempt_model.get_attempt(parse_object_id(attempt_id))
    if attempt is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    interview = await interview_model.get_interview(attempt["interview_id"])
    company = await company_model.get_company(attempt["company_id"])
    return {
        "company_name": company["name"] if company else "",
        "interview_title": interview["title"] if interview else "",
        "role": interview.get("role", "") if interview else "",
        "time_limit_minutes": attempt["time_limit_minutes"],
        "question_count": len(attempt.get("questions_snapshot", [])),
        "expires_at": attempt["expires_at"].isoformat() if attempt.get("expires_at") else None,
        "status": attempt["status"],
    }


async def start_attempt(user: dict, attempt_id: str) -> dict:
    """The atomic start gate. Returns LiveKit connection details."""
    db = get_db()
    oid = parse_object_id(attempt_id)
    now = datetime.now(timezone.utc)

    # ONE conditional update: succeeds only if the attempt is still
    # `invited` AND belongs to one of the candidate's verified emails.
    attempt = await db.attempts.find_one_and_update(
        {
            "_id": oid,
            "status": "invited",
            "candidate_email": {"$in": user["verified_emails"]},
        },
        {"$set": {"status": "in_progress", "started_at": now}},
        return_document=True,
    )

    if attempt is None:
        # Work out WHY, without leaking information to the wrong person.
        existing = await attempt_model.get_attempt(oid)
        if existing is None or existing["candidate_email"] not in user["verified_emails"]:
            raise HTTPException(status_code=404, detail="Interview not found")
        expires_at = existing.get("expires_at")
        if expires_at and expires_at.replace(tzinfo=timezone.utc) < now:
            raise HTTPException(status_code=410, detail="This interview link has expired")
        raise HTTPException(status_code=409, detail="Interview already started or finished")

    # Expiry check for the attempt we just claimed; roll back if expired.
    expires_at = attempt.get("expires_at")
    if expires_at and expires_at.replace(tzinfo=timezone.utc) < now:
        await db.attempts.update_one(
            {"_id": oid}, {"$set": {"status": "invited", "started_at": None}}
        )
        raise HTTPException(status_code=410, detail="This interview link has expired")

    try:
        connection = livekit_service.mint_candidate_token(
            attempt_id=str(oid),
            candidate_email=attempt["candidate_email"],
            time_limit_minutes=attempt["time_limit_minutes"],
        )
        await livekit_service.dispatch_agent(connection["room_name"])
    except Exception:
        # Token minting failed: give the attempt back so it isn't burned.
        await db.attempts.update_one(
            {"_id": oid}, {"$set": {"status": "invited", "started_at": None}}
        )
        raise HTTPException(status_code=502, detail="Could not start the voice room")

    return connection
