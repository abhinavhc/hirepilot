"""Scoring parser tests: the LLM reply must become a valid Scorecard
or raise ScoringError (which triggers the one automatic retry)."""
import json

import pytest

from services.scoring_service import ScoringError, parse_scorecard

VALID = {
    "overall_score": 7.5,
    "recommendation": "yes",
    "summary": "Solid answers with clear examples.",
    "strengths": ["Clear communication"],
    "growth_areas": ["More depth on system design"],
    "per_question": [
        {"question_index": 0, "score": 8, "notes": "Good example"},
        {"question_index": 1, "score": 7, "notes": "Adequate"},
    ],
}


def test_valid_json():
    card = parse_scorecard(json.dumps(VALID))
    assert card.overall_score == 7.5
    assert card.recommendation == "yes"
    assert len(card.per_question) == 2


def test_code_fenced_json():
    raw = "```json\n" + json.dumps(VALID) + "\n```"
    assert parse_scorecard(raw).overall_score == 7.5


def test_malformed_json_rejected():
    with pytest.raises(ScoringError):
        parse_scorecard("The candidate did great! Score: 9/10")


def test_missing_fields_rejected():
    broken = dict(VALID)
    del broken["summary"]
    with pytest.raises(ScoringError):
        parse_scorecard(json.dumps(broken))


def test_out_of_range_score_rejected():
    broken = dict(VALID, overall_score=42)
    with pytest.raises(ScoringError):
        parse_scorecard(json.dumps(broken))


def test_bad_recommendation_rejected():
    broken = dict(VALID, recommendation="definitely_hire")
    with pytest.raises(ScoringError):
        parse_scorecard(json.dumps(broken))
