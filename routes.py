from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.constants import APPROVER_ROLES
from app.models import User, Engagement, Availability, Allocation
from app.services import common, planner, engagements

bp = Blueprint("planner", __name__, url_prefix="/planner")


def _parse_week(week_str: str | None) -> date:
    if week_str:
        try:
            return common.week_start(date.fromisoformat(week_str))
        except ValueError:
            pass
    return common.week_start(common.today())


@bp.route("/")
@common.login_required
def index():
    base_week = _parse_week(request.args.get("week"))
    # 展示当前选定周及未来 3 周（共 4 周）
    weeks = [base_week + timedelta(weeks=i) for i in range(4)]

    users = User.query.filter_by(is_active=True).order_by(User.id).all()
    active_engagements = (
        Engagement.query.filter(Engagement.status != "completed")
        .order_by(Engagement.code)
        .all()
    )

    # 构建网格数据：rows[user] -> 每周的 available, allocated, over, details
    grid = []
    for u in users:
        week_cells = []
        for wk in weeks:
            avail = planner.available_hours(u.id, wk)
            alloc = planner.allocated_hours(u.id, wk)
            alloc_items = Allocation.query.filter_by(user_id=u.id, week_start=wk).all()
            week_cells.append(
                {
                    "week_start": wk,
                    "available": avail,
                    "allocated": alloc,
                    "over": alloc > avail,
                    "items": alloc_items,
                }
            )
        grid.append({"user": u, "cells": week_cells})

    over_list = planner.list_over_allocations()
    prev_week = (base_week - timedelta(weeks=1)).isoformat()
    next_week = (base_week + timedelta(weeks=1)).isoformat()

    return render_template(
        "planner/index.html",
        base_week=base_week,
        weeks=weeks,
        grid=grid,
        users=users,
        engagements=active_engagements,
        over_list=over_list,
        prev_week=prev_week,
        next_week=next_week,
        can_edit=(common.current_user().role in APPROVER_ROLES),
    )


@bp.route("/allocate", methods=["POST"])
@common.login_required
@common.role_required(*APPROVER_ROLES)
def allocate():
    user_id = request.form.get("user_id", type=int)
    engagement_id = request.form.get("engagement_id", type=int)
    week_str = request.form.get("week_start")
    hours = request.form.get("hours", type=float)

    wk = _parse_week(week_str)
    user = db.session.get(User, user_id)
    eng = db.session.get(Engagement, engagement_id)

    if not user or not eng or hours is None or hours <= 0:
        flash("Invalid allocation input. Hours must be greater than 0.", "danger")
        return redirect(url_for("planner.index", week=wk.isoformat()))

    # 若员工尚未被指派到该 engagement，自动调用 B 的 assign_staff
    if eng.manager_id != user.id:
        engagements.assign_staff(eng.id, user.id)

    # 同一组 (user_id, engagement_id, week_start) 再次保存时更新 hours
    existing = Allocation.query.filter_by(
        user_id=user.id, engagement_id=eng.id, week_start=wk
    ).first()
    if existing:
        existing.hours = hours
        existing.created_by_id = common.current_user().id
    else:
        db.session.add(
            Allocation(
                user_id=user.id,
                engagement_id=eng.id,
                week_start=wk,
                hours=hours,
                created_by_id=common.current_user().id,
            )
        )
    db.session.commit()

    # 检查是否超额：超额仍然保存，但 flash warning
    total_alloc = planner.allocated_hours(user.id, wk)
    avail = planner.available_hours(user.id, wk)
    if total_alloc > avail:
        flash(
            f"Over-allocation warning: {user.name}: {total_alloc:.1f}h allocated / {avail:.1f}h available (week of {wk.isoformat()})",
            "warning",
        )
    else:
        flash(
            f"Allocated {hours:.1f}h to {user.name} on {eng.code} (week of {wk.isoformat()}).",
            "success",
        )

    return redirect(url_for("planner.index", week=wk.isoformat()))


@bp.route("/availability", methods=["POST"])
@common.login_required
@common.role_required(*APPROVER_ROLES)
def set_availability():
    user_id = request.form.get("user_id", type=int)
    week_str = request.form.get("week_start")
    avail_hours = request.form.get("available_hours", type=float)
    note = (request.form.get("note") or "").strip()

    wk = _parse_week(week_str)
    user = db.session.get(User, user_id)

    if not user or avail_hours is None or avail_hours < 0:
        flash("Invalid availability input.", "danger")
        return redirect(url_for("planner.index", week=wk.isoformat()))

    record = Availability.query.filter_by(user_id=user.id, week_start=wk).first()
    if record:
        record.available_hours = avail_hours
        record.note = note
    else:
        db.session.add(
            Availability(
                user_id=user.id,
                week_start=wk,
                available_hours=avail_hours,
                note=note,
            )
        )
    db.session.commit()
    flash(
        f"Updated availability for {user.name} (week of {wk.isoformat()}) to {avail_hours:.1f}h.",
        "success",
    )
    return redirect(url_for("planner.index", week=wk.isoformat()))