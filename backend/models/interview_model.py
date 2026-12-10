"""Interview template documents: questions + rubrics + limits.
Attempts snapshot these questions at invite time, so editing a template
later can never change an in-flight interview."""
from datetime import datetime, timezone

from bson import ObjectId

from config.database import get_db


async def create_interview(company_id: ObjectId, data: dict) -> dict:
    db = get_db()
    doc = {
        "company_id": company_id,
        "title": data["title"],
        "role": data.get("role", ""),
        "questions": data["questions"],
        "time_limit_minutes": data["time_limit_minutes"],
        "expires_at": data.get("expires_at"),
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.interviews.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def list_interviews(company_id: ObjectId) -> list[dict]:
    cursor = get_db().interviews.find({"company_id": company_id}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def get_interview(interview_id: ObjectId) -> dict | None:
    return await get_db().interviews.find_one({"_id": interview_id})


async def delete_interview(interview_id: ObjectId) -> None:
    db = get_db()
    await db.attempts.delete_many({"interview_id": interview_id})
    await db.interviews.delete_one({"_id": interview_id})
