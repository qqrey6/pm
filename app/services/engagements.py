"""Engagement services (PLAN.md 8.3). Owner: B.

STUBS from A's skeleton: the signatures are the contract other modules call.
B replaces the bodies; do not rename functions or change their arguments.
"""
from app.constants import ENGAGEMENT_STATUSES


def assign_staff(engagement_id, user_id) -> None:
    """Add user to engagement_staff; do nothing if already assigned. D's planner calls this too."""
    raise NotImplementedError("TODO(B): assign_staff")


def unassign_staff(engagement_id, user_id) -> None:
    raise NotImplementedError("TODO(B): unassign_staff")


def is_overdue(e) -> bool:
    """e.deadline < today() and e.status != 'completed'."""
    return False  # TODO(B)


def is_over_budget(e) -> bool:
    """timesheets.actual_hours(e.id) > e.budgeted_hours."""
    return False  # TODO(B)


def list_overdue() -> list:
    return []  # TODO(B)


def list_over_budget() -> list:
    return []  # TODO(B)


def count_by_status() -> dict:
    """Every status in ENGAGEMENT_STATUSES as a key, 0 when none."""
    return {s: 0 for s in ENGAGEMENT_STATUSES}  # TODO(B)


def list_awaiting_review() -> list:
    """Engagements with status 'under_review'."""
    return []  # TODO(B)
