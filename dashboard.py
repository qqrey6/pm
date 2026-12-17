from app.services import engagements, planner, tax, timesheets


def get_dashboard_data() -> dict:
    """Aggregate summary data from other modules without duplicating business logic."""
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