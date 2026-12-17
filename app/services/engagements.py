from datetime import datetime
from app import db
from app.models import Engagement, EngagementStaff, User
from app.constants import ENGAGEMENT_STATUSES
from app.services import common

# 调用 D 的 timesheets service；若 D 尚未合并代码，先启用临时 stub 防止报错
try:
    from app.services import timesheets as ts_service
except ImportError:
    ts_service = None


def _get_actual_hours(engagement_id: int) -> float:
    if ts_service and hasattr(ts_service, "actual_hours"):
        return float(ts_service.actual_hours(engagement_id))
    # TODO: 等 D 完成后删除此 fallback stub
    return 0.0


def _get_actual_cost(engagement_id: int) -> float:
    if ts_service and hasattr(ts_service, "actual_cost"):
        return float(ts_service.actual_cost(engagement_id))
    # TODO: 等 D 完成后删除此 fallback stub
    return 0.0


def generate_engagement_code() -> str:
    """生成格式为 E0001 的唯一编号"""
    last = Engagement.query.order_by(Engagement.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    code = f"E{next_num:04d}"
    while Engagement.query.filter_by(code=code).first() is not None:
        next_num += 1
        code = f"E{next_num:04d}"
    return code


def assign_staff(engagement_id: int, user_id: int) -> None:
    """将员工指派到 engagement（幂等：已指派过则什么都不做；D 的 planner 也会调用）。

    Engagement.staff 是 viewonly 关系（PLAN 6），所以直接写 engagement_staff 表。
    """
    engagement = db.session.get(Engagement, engagement_id)
    user = db.session.get(User, user_id)
    if not engagement or not user:
        return
    exists = EngagementStaff.query.filter_by(
        engagement_id=engagement_id, user_id=user_id).first()
    if exists is None:
        db.session.add(EngagementStaff(engagement_id=engagement_id, user_id=user_id))
        db.session.commit()
        db.session.expire(engagement, ["staff", "staff_links"])


def unassign_staff(engagement_id: int, user_id: int) -> None:
    """从 engagement 移除已指派的员工"""
    link = EngagementStaff.query.filter_by(
        engagement_id=engagement_id, user_id=user_id).first()
    if link is not None:
        db.session.delete(link)
        db.session.commit()
        engagement = db.session.get(Engagement, engagement_id)
        if engagement is not None:
            db.session.expire(engagement, ["staff", "staff_links"])


def is_overdue(e: Engagement) -> bool:
    """e.deadline < today() 且 e.status != 'completed'"""
    return e.deadline < common.today() and e.status != "completed"


def is_over_budget(e: Engagement) -> bool:
    """timesheets.actual_hours(e.id) > e.budgeted_hours"""
    return _get_actual_hours(e.id) > e.budgeted_hours


def get_hours_summary(e: Engagement) -> dict:
    """辅助函数：供页面展示 budget、actual hours、variance 和 actual cost"""
    actual = _get_actual_hours(e.id)
    cost = _get_actual_cost(e.id)
    variance = round(actual - e.budgeted_hours, 2)
    return {
        "actual_hours": actual,
        "actual_cost": cost,
        "variance_hours": variance,
    }


def list_overdue() -> list[Engagement]:
    return [e for e in Engagement.query.order_by(Engagement.deadline.asc()).all() if is_overdue(e)]


def list_over_budget() -> list[Engagement]:
    return [e for e in Engagement.query.order_by(Engagement.id.desc()).all() if is_over_budget(e)]


def count_by_status() -> dict[str, int]:
    """四个状态都要有 key，没有记录的填 0"""
    counts = {st: 0 for st in ENGAGEMENT_STATUSES}
    for e in Engagement.query.all():
        if e.status in counts:
            counts[e.status] += 1
    return counts


def list_awaiting_review() -> list[Engagement]:
    """status == 'under_review'"""
    return Engagement.query.filter_by(status="under_review").order_by(Engagement.deadline.asc()).all()
