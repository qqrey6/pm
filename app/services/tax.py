"""Tax-deadline services (PLAN.md 8.6). Owner: C.

STUBS from A's skeleton: the signatures are the contract other modules call.
C replaces the bodies; do not rename functions or change their arguments.
"""
from app.constants import UPCOMING_DAYS


def basis_period_start(client, year):
    """fye_month == 12 -> date(year, 1, 1); otherwise date(year - 1, fye_month + 1, 1)."""
    raise NotImplementedError("TODO(C): basis_period_start")


def calculate_due_date(rule, client, year):
    """Base date + offset_months + offset_days; None if the base date is missing."""
    raise NotImplementedError("TODO(C): calculate_due_date")


def list_upcoming(days=UPCOMING_DAYS) -> list:
    """Pending deadlines with today() <= due_date <= today() + days."""
    return []  # TODO(C)


def list_overdue() -> list:
    """Pending deadlines with due_date < today()."""
    return []  # TODO(C)


def mark_completed(deadline_id, user_id, evidence_note) -> None:
    """Raise ValueError if evidence_note is empty."""
    raise NotImplementedError("TODO(C): mark_completed")
