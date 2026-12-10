"""Interview template + invite controllers (recruiter side).

Every function receives the company user from the auth middleware and
checks ownership: a recruiter can only touch their own company's data.
"""
from fastapi import HTTPException

from config.database import get_db
from models import attempt_model, interview_model
from schemas.schemas import InterviewCreate, InvitesCreate
from utils.helpers import parse_object_id
from utils.serializers import attempt_recruiter_view, interview_view


async def _owned_interview(user: dict, interview_id: str) -> dict:
    interview = await interview_model.get_interview(parse_object_id(interview_id))
    if interview is None or interview["company_id"] != user["company_id"]:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


async def create_interview(user: dict, payload: InterviewCreate) -> dict:
    data = payload.model_dump()
    data["questions"] = [q.model_dump() for q in payload.questions]
    interview = await interview_model.create_interview(user["company_id"], data)
    return interview_view(interview, attempt_count=0)


async def list_interviews(user: dict) -> list[dict]:
    interviews = await interview_model.list_interviews(user["company_id"])
    db = get_db()
    views = []
    for interview in interviews:
        count = await db.attempts.count_documents({"interview_id": interview["_id"]})
        views.append(interview_view(interview, attempt_count=count))
    return views


async def get_interview_detail(user: dict, interview_id: str) -> dict:
    interview = await _owned_interview(user, interview_id)
    attempts = await attempt_model.list_attempts_for_interview(interview["_id"])
    view = interview_view(interview, attempt_count=len(attempts))
    view["attempts"] = [attempt_recruiter_view(a) for a in attempts]
    return view


async def invite_candidates(user: dict, interview_id: str, payload: InvitesCreate) -> dict:
    interview = await _owned_interview(user, interview_id)
    created, skipped = await attempt_model.create_attempts(interview, payload.emails)
    return {
        "invited": [attempt_recruiter_view(a) for a in created],
        "skipped_duplicates": skipped,
    }


async def delete_interview(user: dict, interview_id: str) -> dict:
    interview = await _owned_interview(user, interview_id)
    await interview_model.delete_interview(interview["_id"])
    return {"deleted": True}
