"""Email normalisation, id parsing and invite validation."""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from schemas.schemas import InterviewCreate, InvitesCreate
from utils.helpers import is_valid_email, normalize_email, parse_object_id


def test_normalize_email():
    assert normalize_email("  Alice@Example.COM ") == "alice@example.com"


def test_is_valid_email():
    assert is_valid_email("a@b.com")
    assert not is_valid_email("not-an-email")
    assert not is_valid_email("a@b")


def test_parse_object_id():
    assert str(parse_object_id("64b000000000000000000001")) == "64b000000000000000000001"
    with pytest.raises(HTTPException):
        parse_object_id("abc")


def test_invites_dedupe_and_normalize():
    payload = InvitesCreate(emails=["A@x.com", "a@x.com", " b@y.com "])
    assert payload.emails == ["a@x.com", "b@y.com"]


def test_invites_reject_bad_email():
    with pytest.raises(ValidationError):
        InvitesCreate(emails=["nope"])


def test_interview_limits():
    with pytest.raises(ValidationError):  # title too short
        InterviewCreate(title="ab", questions=[{"text": "Q?"}])
    with pytest.raises(ValidationError):  # too many questions
        InterviewCreate(title="Valid title", questions=[{"text": "Q?"}] * 11)
    with pytest.raises(ValidationError):  # time limit out of range
        InterviewCreate(title="Valid title", questions=[{"text": "Q?"}], time_limit_minutes=3)
