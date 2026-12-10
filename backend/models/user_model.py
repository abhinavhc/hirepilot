"""User records: one document per Clerk account.

The user document links a Clerk identity to (optionally) the company they
own. `emails` stores the verified emails last seen from Clerk.
"""
from datetime import datetime, timezone

from config.database import get_db


async def upsert_user(clerk_id: str, emails: list[str]) -> dict:
    db = get_db()
    now = datetime.now(timezone.utc)
    doc = await db.users.find_one_and_update(
        {"clerk_id": clerk_id},
        {
            "$set": {"emails": emails, "updated_at": now},
            "$setOnInsert": {"clerk_id": clerk_id, "company_id": None, "created_at": now},
        },
        upsert=True,
        return_document=True,
    )
    return doc
