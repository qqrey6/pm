"""Timesheet and time-costing services (PLAN.md 8.4). Owner: D.

STUBS from A's skeleton: the signatures are the contract other modules call.
D replaces the bodies; do not rename functions or change their arguments.
"""


def actual_hours(engagement_id) -> float:
    """Sum of entry hours in APPROVED timesheets only."""
    return 0.0  # TODO(D)


def actual_cost(engagement_id) -> float:
    """Sum of entry hours x that user's cost_rate, approved timesheets only."""
    return 0.0  # TODO(D)


def variance_hours(engagement_id) -> float:
    """actual - budgeted; positive means over budget."""
    return 0.0  # TODO(D)


def can_approve(approver, ts) -> tuple:
    """(False, reason) if approver is not manager/partner, is the timesheet owner
    ('You cannot approve your own timesheet.'), or ts.status != 'submitted'."""
    return (False, "Not implemented yet")  # TODO(D)


def list_awaiting_review() -> list:
    """Timesheets with status 'submitted'."""
    return []  # TODO(D)
