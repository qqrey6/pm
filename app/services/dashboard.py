"""Dashboard data (PLAN.md 8.7). Owner: E.

Only combines the other modules' functions; no business logic of its own.
Works now with the stubs and fills in as B, C and D finish theirs.
"""
from app.services import engagements, planner, tax, timesheets


def get_dashboard_data() -> dict:
    return {
        "engagements_by_status": engagements.count_by_status(),
        "upcoming_deadlines": tax.list_upcoming(),
        "overdue_deadlines": tax.list_overdue(),
        "over_budget": engagements.list_over_budget(),
        "overdue_engagements": engagements.list_overdue(),
        "over_allocations": planner.list_over_allocations(),
        "timesheets_awaiting_review": timesheets.list_awaiting_review(),
        "engagements_awaiting_review": engagements.list_awaiting_review(),
    }
