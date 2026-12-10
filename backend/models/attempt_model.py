"""Attempt documents: one per (interview, candidate email) invite.

An attempt carries a SNAPSHOT of the questions, the live transcript
(appended turn by turn during the voice call), its lifecycle status,
and finally the scorecard in `result`.
"""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from config.database import get_db


async def create_attempts(interview: dict, emails: list[str]) -> tuple[list[dict], list[str]]:
    """Create one attempt per email. Returns (created, skipped_duplicates)."""
    db = get_db()
    created, skipped = [], []
    for email in emails:
        doc = {
            "interview_id": interview["_id"],
            "company_id": interview["company_id"],
            "candidate_email": email,
            "status": "invited",
            "questions_snapshot": interview["questions"],
            "time_limit_minutes": interview["time_limit_minutes"],
            "expires_at": interview.get("expires_at"),
            "transcript": [],
            "result": None,
            "started_at": None,
            "completed_at": None,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            result = await db.attempts.insert_one(doc)
            doc["_id"] = result.inserted_id
            created.append(doc)
        except DuplicateKeyError:
            skipped.append(email)  # already invited -> skip, do not error
    return created, skipped


async def get_attempt(attempt_id: ObjectId) -> dict | None:
    return await get_db().attempts.find_one({"_id": attempt_id})


async def list_attempts_for_company(company_id: ObjectId) -> list[dict]:
    cursor = get_db().attempts.find({"company_id": company_id}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def list_attempts_for_interview(interview_id: ObjectId) -> list[dict]:
    cursor = get_db().attempts.find({"interview_id": interview_id}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def list_attempts_for_emails(emails: list[str]) -> list[dict]:
    cursor = get_db().attempts.find({"candidate_email": {"$in": emails}}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def reset_attempt(attempt_id: ObjectId) -> dict | None:
    """Back to `invited` with a clean transcript/result so the candidate
    can retry. Only legal from scored / abandoned / score_failed."""
    return await get_db().attempts.find_one_and_update(
        {"_id": attempt_id, "status": {"$in": ["scored", "abandoned", "score_failed"]}},
        {"$set": {"status": "invited", "transcript": [], "result": None,
                  "started_at": None, "completed_at": None}},
        return_document=True,
    )


async def delete_attempt(attempt_id: ObjectId) -> bool:
    """Only an invited (not yet started) attempt can be deleted."""
    result = await get_db().attempts.delete_one(
        {"_id": attempt_id, "status": "invited"}
    )
    return result.deleted_count == 1
