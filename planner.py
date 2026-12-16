from datetime import date, timedelta
from sqlalchemy import func
from app import db
from app.models import User, Availability, Allocation
from app.services import common


def available_hours(user_id: int, week_start: date) -> float:
    """有 availability 记录就用它，否则用 weekly_capacity_hours"""
    avail = Availability.query.filter_by(user_id=user_id, week_start=week_start).first()
    if avail is not None:
        return float(avail.available_hours)
    user = db.session.get(User, user_id)
    return float(user.weekly_capacity_hours) if user else 0.0


def allocated_hours(user_id: int, week_start: date) -> float:
    """该周所有 allocations.hours 的总和"""
    total = (
        db.session.query(func.coalesce(func.sum(Allocation.hours), 0.0))
        .filter_by(user_id=user_id, week_start=week_start)
        .scalar()
    )
    return float(total or 0.0)


def is_over_allocated(user_id: int, week_start: date) -> bool:
    """allocated > available"""
    return allocated_hours(user_id, week_start) > available_hours(user_id, week_start)


def list_over_allocations(week_start: date | None = None) -> list[dict]:
    """
    不传 week_start 时，检查本周和未来 4 周（共 5 周）。
    每项格式：{"user": User, "week_start": date, "allocated": float, "available": float}
    """
    if week_start is not None:
        weeks = [common.week_start(week_start)]
    else:
        w0 = common.week_start(common.today())
        weeks = [w0 + timedelta(weeks=i) for i in range(5)]

    active_users = User.query.filter_by(is_active=True).order_by(User.id).all()
    results = []
    for wk in weeks:
        for u in active_users:
            alloc = allocated_hours(u.id, wk)
            avail = available_hours(u.id, wk)
            if alloc > avail:
                results.append(
                    {
                        "user": u,
                        "week_start": wk,
                        "allocated": alloc,
                        "available": avail,
                    }
                )
    return results