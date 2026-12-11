"""HirePilot voice interviewer — a standalone LiveKit Agents worker.

Run it in its own terminal:  python agent.py dev
It waits for rooms named `attempt-<attempt_id>`, joins when a candidate
starts, and runs the spoken interview:

    Silero VAD (detects speech) -> Groq Whisper (speech to text)
    -> Groq LLM (the interviewer) -> Groq Orpheus (text to speech)

Every turn is appended to the attempt's transcript in MongoDB as it
happens. When the interviewer says the closing line, the attempt is
marked completed and scoring runs automatically. If the candidate
leaves early or the time limit passes, the attempt is abandoned.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone

from bson import ObjectId
from livekit import agents
import httpx
from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli
from livekit.agents import tts as lk_tts
from livekit.plugins import openai, silero

from config.database import get_db
from config.settings import settings
from models import company_model, interview_model
from services import scoring_service
from utils.interviewer_prompt import build_interviewer_prompt

logger = logging.getLogger("hirepilot-agent")
CLOSING_LINE = "That completes our interview"

class _GroqTTSStream(lk_tts.ChunkedStream):
    """One Groq Orpheus speech request, returned as WAV audio."""

    def __init__(self, *, tts, input_text, conn_options, api_key):
        super().__init__(tts=tts, input_text=input_text, conn_options=conn_options)
        self._api_key = api_key

    async def _run(self, output_emitter) -> None:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/audio/speech",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": "canopylabs/orpheus-v1-english",
                    "input": self._input_text[:200],
                    "voice": "troy",
                    "response_format": "wav",
                },
            )
            if resp.status_code != 200:
                logger.error("Groq TTS %s: %s", resp.status_code, resp.text[:500])
                resp.raise_for_status()
        output_emitter.initialize(
            request_id=uuid.uuid4().hex,
            sample_rate=24000,
            num_channels=1,
            mime_type="audio/wav",
        )
        output_emitter.push(resp.content)
        output_emitter.flush()


class GroqTTS(lk_tts.TTS):
    """Groq Orpheus TTS.

    The LiveKit OpenAI plugin cannot be used here: it adds a
    `stream_format` field to every speech request and Groq rejects
    unknown fields with HTTP 400, so we call Groq directly.
    """

    def __init__(self, *, api_key: str):
        super().__init__(
            capabilities=lk_tts.TTSCapabilities(streaming=False),
            sample_rate=24000,
            num_channels=1,
        )
        self._api_key = api_key

    def synthesize(self, text, *, conn_options=None):
        from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS

        return _GroqTTSStream(
            tts=self,
            input_text=text,
            conn_options=conn_options or DEFAULT_API_CONNECT_OPTIONS,
            api_key=self._api_key,
        )



async def append_turn(attempt_id: ObjectId, speaker: str, text: str) -> None:
    if not text.strip():
        return
    await get_db().attempts.update_one(
        {"_id": attempt_id},
        {"$push": {"transcript": {
            "speaker": speaker,
            "text": text.strip(),
            "at": datetime.now(timezone.utc).isoformat(),
        }}},
    )


async def finish_attempt(attempt_id: ObjectId, completed: bool) -> None:
    db = get_db()
    if completed:
        await db.attempts.update_one(
            {"_id": attempt_id, "status": "in_progress"},
            {"$set": {"status": "completed",
                      "completed_at": datetime.now(timezone.utc)}},
        )
        try:
            await scoring_service.score_attempt(attempt_id)
        except scoring_service.ScoringError as exc:
            logger.error("Scoring failed for %s: %s", attempt_id, exc)
    else:
        await db.attempts.update_one(
            {"_id": attempt_id, "status": "in_progress"},
            {"$set": {"status": "abandoned"}},
        )


async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    room_name = ctx.room.name  # attempt-<attempt_id>
    attempt_id = ObjectId(room_name.removeprefix("attempt-"))

    db = get_db()
    attempt = await db.attempts.find_one({"_id": attempt_id})
    if attempt is None:
        logger.error("Attempt %s not found; leaving room", attempt_id)
        return
    interview = await interview_model.get_interview(attempt["interview_id"])
    company = await company_model.get_company(attempt["company_id"])
    questions = attempt.get("questions_snapshot", [])

    instructions = build_interviewer_prompt(
        company_name=company["name"] if company else "our company",
        role=(interview or {}).get("role", ""),
        questions=questions,
    )

    # Voice pipeline: Groq serves Whisper STT, the LLM and Orpheus TTS
    # through its OpenAI-compatible API (one key for the whole pipeline).
    session = AgentSession(
        vad=silero.VAD.load(),
        stt=openai.STT(
            model="whisper-large-v3-turbo",
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.groq_api_key,
        ),
        llm=openai.LLM(
            model=settings.interviewer_llm_model,
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.groq_api_key,
        ),
        tts=GroqTTS(api_key=settings.groq_api_key),
    )

    finished = asyncio.Event()
    completed_cleanly = {"value": False}

    @session.on("user_input_transcribed")
    def _on_user_turn(event) -> None:
        if event.is_final:
            asyncio.create_task(append_turn(attempt_id, "candidate", event.transcript))

    @session.on("conversation_item_added")
    def _on_agent_turn(event) -> None:
        item = event.item
        if getattr(item, "role", None) == "assistant":
            text = item.text_content or ""
            asyncio.create_task(append_turn(attempt_id, "interviewer", text))
            if CLOSING_LINE in text:
                completed_cleanly["value"] = True
                finished.set()

    @ctx.room.on("participant_disconnected")
    def _on_leave(_participant) -> None:
        finished.set()

    await session.start(agent=Agent(instructions=instructions), room=ctx.room)
    await session.generate_reply(
        instructions="Greet the candidate warmly in one sentence, then ask question 1."
    )

    # Wait for the closing line, the candidate leaving, or the time limit.
    try:
        await asyncio.wait_for(
            finished.wait(), timeout=attempt["time_limit_minutes"] * 60
        )
    except asyncio.TimeoutError:
        logger.info("Time limit reached for attempt %s", attempt_id)

    await finish_attempt(attempt_id, completed=completed_cleanly["value"])
    ctx.shutdown()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name="hirepilot-interviewer"))
