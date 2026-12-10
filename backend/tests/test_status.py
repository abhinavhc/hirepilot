"""Attempt lifecycle transition rules."""
from utils.status import can_transition


def test_happy_path():
    assert can_transition("invited", "in_progress")
    assert can_transition("in_progress", "completed")
    assert can_transition("completed", "scored")


def test_failure_and_reset_paths():
    assert can_transition("in_progress", "abandoned")
    assert can_transition("completed", "score_failed")
    assert can_transition("score_failed", "scored")   # rescore
    assert can_transition("scored", "invited")        # reset
    assert can_transition("abandoned", "invited")     # reset


def test_illegal_moves():
    assert not can_transition("invited", "completed")   # cannot skip the interview
    assert not can_transition("invited", "scored")
    assert not can_transition("in_progress", "invited")  # no going back mid-call
    assert not can_transition("scored", "in_progress")   # must reset first
    assert not can_transition("completed", "invited")
