"""Small shared helpers: email normalisation and ObjectId parsing."""
import re

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email: str) -> str:
    """Trim + lowercase so ' Alice@Example.com ' and 'alice@example.com'
    are always treated as the same person."""
    return email.strip().lower()


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(normalize_email(email)))


def parse_object_id(value: str) -> ObjectId:
    """Turn a string id from the URL into a MongoDB ObjectId.
    A malformed id is a client error (400), never a crash."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=400, detail="Invalid id format")
