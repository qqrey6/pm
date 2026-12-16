from sqlalchemy import func
from app import db
from app.constants import APPROVER_ROLES
from app.models import User, Engagement, Timesheet, TimesheetEntry


def actual_hours(engagement_id: int) -> float:
    """只计算 status='approved' 的 timesheet 里的 entries"""
    total = (
        db.session.query(func.coalesce(func.sum(TimesheetEntry.hours), 0.0))
        .join(Timesheet, TimesheetEntry.timesheet_id == Timesheet.id)
        .filter(
            TimesheetEntry.engagement_id == engagement_id,
            Timesheet.status == "approved",
        )
        .scalar()
    )
    return float(total or 0.0)


def actual_cost(engagement_id: int) -> float:
    """每条 approved entry 的 hours × 该员工的 cost_rate，再加总"""
    total = (
        db.session.query(
            func.coalesce(func.sum(TimesheetEntry.hours * User.cost_rate), 0.0)
        )
        .join(Timesheet, TimesheetEntry.timesheet_id == Timesheet.id)
        .join(User, Timesheet.user_id == User.id)
        .filter(
            TimesheetEntry.engagement_id == engagement_id,
            Timesheet.status == "approved",
        )
        .scalar()
    )
    return float(total or 0.0)


def variance_hours(engagement_id: int) -> float:
    """actual - budgeted；正数表示超出预算"""
    eng = db.session.get(Engagement, engagement_id)
    if not eng:
        return 0.0
    return actual_hours(engagement_id) - float(eng.budgeted_hours)


def can_approve(approver: User | None, ts: Timesheet) -> tuple[bool, str]:
    """
    检查是否允许审批：
    - approver 不是 manager 或 partner -> False
    - approver.id == ts.user_id -> False ("You cannot approve your own timesheet.")
    - ts.status 不是 'submitted' -> False
    """
    if approver is None or approver.role not in APPROVER_ROLES:
        return False, "Only managers or partners can approve timesheets."
    if approver.id == ts.user_id:
        return False, "You cannot approve your own timesheet."
    if ts.status != "submitted":
        return False, f"Cannot review a timesheet with status '{ts.status}'."
    return True, ""


def list_awaiting_review() -> list[Timesheet]:
    """返回所有 status == 'submitted' 的 timesheet"""
    return (
        Timesheet.query.filter_by(status="submitted")
        .order_by(Timesheet.week_start.desc(), Timesheet.submitted_at.asc())
        .all()
    )