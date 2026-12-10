"""Attempt status lifecycle — the single source of truth.

    invited ──start──▶ in_progress ──finish──▶ completed ──score──▶ scored
                          │                        │
                          │                        └──score fails──▶ score_failed ──rescore──▶ scored
                          └──timeout/exit──▶ abandoned

    scored / abandoned / score_failed ──recruiter reset──▶ invited
"""

STATUSES = ["invited", "in_progress", "completed", "abandoned", "scored", "score_failed"]

# Which moves are legal from each status
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "invited": {"in_progress"},
    "in_progress": {"completed", "abandoned"},
    "completed": {"scored", "score_failed"},
    "score_failed": {"scored", "invited"},   # rescore, or reset for a retry
    "scored": {"invited"},                  # reset for a retry
    "abandoned": {"invited"},               # reset for a retry
}


def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())
