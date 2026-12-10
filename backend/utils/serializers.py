"""Serializers: turn raw MongoDB documents into safe API responses.

There are two views of an attempt on purpose:
- recruiter view: everything, including transcript and scorecard
- candidate view: only what the candidate may see (NEVER scores/notes)
"""
from datetime import datetime, timezone


def _iso(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return value


def company_view(doc: dict) -> dict:
    return {"id": str(doc["_id"]), "name": doc["name"], "created_at": _iso(doc.get("created_at"))}


def interview_view(doc: dict, attempt_count: int | None = None) -> dict:
    view = {
        "id": str(doc["_id"]),
        "company_id": str(doc["company_id"]),
        "title": doc["title"],
        "role": doc.get("role", ""),
        "questions": doc["questions"],
        "time_limit_minutes": doc["time_limit_minutes"],
        "expires_at": _iso(doc.get("expires_at")),
        "created_at": _iso(doc.get("created_at")),
    }
    if attempt_count is not None:
        view["attempt_count"] = attempt_count
    return view


def attempt_recruiter_view(doc: dict) -> dict:
    """Full view for the owning company only."""
    return {
        "id": str(doc["_id"]),
        "interview_id": str(doc["interview_id"]),
        "candidate_email": doc["candidate_email"],
        "status": doc["status"],
        "questions_snapshot": doc.get("questions_snapshot", []),
        "transcript": doc.get("transcript", []),
        "result": doc.get("result"),
        "started_at": _iso(doc.get("started_at")),
        "completed_at": _iso(doc.get("completed_at")),
        "created_at": _iso(doc.get("created_at")),
    }


def attempt_candidate_view(doc: dict) -> dict:
    """Candidate-safe view: no transcript, no score, no internal notes."""
    return {
        "id": str(doc["_id"]),
        "interview_id": str(doc["interview_id"]),
        "status": doc["status"],
        "created_at": _iso(doc.get("created_at")),
    }
