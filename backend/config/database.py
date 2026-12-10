"""MongoDB connection using PyMongo's async client.

One client is created for the whole process and reused. `get_db()` returns
the database object that every model function uses.
"""
from pymongo import AsyncMongoClient, ASCENDING

from config.settings import settings

_client: AsyncMongoClient | None = None


def get_db():
    global _client
    if _client is None:
        _client = AsyncMongoClient(settings.mongodb_uri)
    return _client[settings.mongodb_db_name]


async def ensure_indexes() -> None:
    """Create the indexes the app relies on. Safe to run on every startup."""
    db = get_db()
    # One user record per Clerk account
    await db.users.create_index("clerk_id", unique=True)
    # Fast lookups: interviews of a company, attempts of an interview,
    # and attempts invited to a candidate email
    await db.interviews.create_index([("company_id", ASCENDING), ("created_at", ASCENDING)])
    await db.attempts.create_index([("interview_id", ASCENDING)])
    await db.attempts.create_index([("candidate_email", ASCENDING)])
    await db.attempts.create_index([("company_id", ASCENDING), ("created_at", ASCENDING)])
    # One attempt per (interview, email) pair -> duplicate invites are impossible
    await db.attempts.create_index(
        [("interview_id", ASCENDING), ("candidate_email", ASCENDING)], unique=True
    )
