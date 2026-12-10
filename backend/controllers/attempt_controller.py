"""Attempt controllers (recruiter side): list, detail, rescore, reset,
delete. Ownership is checked against the caller's company every time."""
from fastapi import HTTPException

from models import attempt_model
from services import scoring_service
from utils.helpers import parse_object_id
from utils.serializers import attempt_recruiter_view


async def _owned_attempt(user: dict, attempt_id: str) -> dict:
    attempt = await attempt_model.get_attempt(parse_object_id(attempt_id))
    if attempt is None or attempt["company_id"] != user["company_id"]:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return attempt


async def list_attempts(user: dict) -> list[dict]:
    attempts = await attempt_model.list_attempts_for_company(user["company_id"])
    return [attempt_recruiter_view(a) for a in attempts]


async def get_attempt_detail(user: dict, attempt_id: str) -> dict:
    attempt = await _owned_attempt(user, attempt_id)
    return attempt_recruiter_view(attempt)


async def rescore_attempt(user: dict, attempt_id: str) -> dict:
    attempt = await _owned_attempt(user, attempt_id)
    if attempt["status"] not in ("completed", "score_failed", "scored"):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot score an attempt in status '{attempt['status']}'",
        )
    try:
        await scoring_service.score_attempt(attempt["_id"])
    except scoring_service.ScoringError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    refreshed = await attempt_model.get_attempt(attempt["_id"])
    return attempt_recruiter_view(refreshed)


async def reset_attempt(user: dict, attempt_id: str) -> dict:
    attempt = await _owned_attempt(user, attempt_id)
    updated = await attempt_model.reset_attempt(attempt["_id"])
    if updated is None:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot reset an attempt in status '{attempt['status']}'",
        )
    return attempt_recruiter_view(updated)


async def delete_attempt(user: dict, attempt_id: str) -> dict:
    attempt = await _owned_attempt(user, attempt_id)
    if not await attempt_model.delete_attempt(attempt["_id"]):
        raise HTTPException(
            status_code=409, detail="Only an invited attempt can be deleted"
        )
    return {"deleted": True}
