"""Company workspace documents. A company owns interviews and attempts;
every recruiter query is filtered by company_id (company isolation)."""
from datetime import datetime, timezone

from bson import ObjectId

from config.database import get_db


async def create_company(owner_clerk_id: str, name: str) -> dict:
    db = get_db()
    doc = {
        "name": name,
        "owner_clerk_id": owner_clerk_id,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.companies.insert_one(doc)
    doc["_id"] = result.inserted_id
    # Link the owner user to this company
    await db.users.update_one(
        {"clerk_id": owner_clerk_id}, {"$set": {"company_id": result.inserted_id}}
    )
    return doc


async def get_company(company_id: ObjectId) -> dict | None:
    return await get_db().companies.find_one({"_id": company_id})
