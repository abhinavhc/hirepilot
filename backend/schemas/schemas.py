"""Pydantic schemas: request/response shapes and validation limits.

Validation limits (enforced here, before any controller runs):
- interview title: 3-120 characters
- questions per interview: 1-10, each question <= 300 chars
- rubric per question: optional, <= 500 chars
- time limit: 5-60 minutes
- invites per request: up to 50 emails
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from utils.helpers import is_valid_email, normalize_email


class QuestionIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    rubric: str | None = Field(default=None, max_length=500)


class CompanyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class InterviewCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    role: str = Field(default="", max_length=120)
    questions: list[QuestionIn] = Field(min_length=1, max_length=10)
    time_limit_minutes: int = Field(default=15, ge=5, le=60)
    expires_at: datetime | None = None


class InvitesCreate(BaseModel):
    emails: list[str] = Field(min_length=1, max_length=50)

    @field_validator("emails")
    @classmethod
    def clean_emails(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for raw in values:
            email = normalize_email(raw)
            if not is_valid_email(email):
                raise ValueError(f"Invalid email address: {raw}")
            if email not in cleaned:  # duplicates inside one request are skipped
                cleaned.append(email)
        return cleaned


class QuestionScore(BaseModel):
    question_index: int = Field(ge=0)
    score: float = Field(ge=0, le=10)
    notes: str = Field(max_length=2000)


class Scorecard(BaseModel):
    """The exact shape the scoring LLM must return. Anything else is
    rejected by Pydantic and triggers one automatic retry."""
    overall_score: float = Field(ge=0, le=10)
    recommendation: Literal["strong_yes", "yes", "maybe", "no"]
    summary: str = Field(max_length=4000)
    strengths: list[str] = Field(max_length=10)
    growth_areas: list[str] = Field(max_length=10)
    per_question: list[QuestionScore]
