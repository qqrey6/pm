"""Staff-planner services (PLAN.md 8.5). Owner: D.

STUBS from A's skeleton: the signatures are the contract other modules call.
D replaces the bodies; do not rename functions or change their arguments.
"""


def available_hours(user_id, week_start) -> float:
    """availability row for that week if any, else users.weekly_capacity_hours."""
    return 40.0  # TODO(D)


def allocated_hours(user_id, week_start) -> float:
    """Sum of allocations.hours for that user and week."""
    return 0.0  # TODO(D)


def is_over_allocated(user_id, week_start) -> bool:
    return False  # TODO(D)


def list_over_allocations(week_start=None) -> list:
    """No week_start: this week and the next 4.
    Items: {"user": User, "week_start": date, "allocated": float, "available": float}."""
    return []  # TODO(D)
