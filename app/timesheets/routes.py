from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.constants import APPROVER_ROLES
from app.models import Engagement, EngagementStaff, Timesheet, TimesheetEntry
from app.services import common, timesheets

bp = Blueprint("timesheets", __name__, url_prefix="/timesheets")


def _parse_week(week_str: str | None) -> date:
    if week_str:
        try:
            return common.week_start(date.fromisoformat(week_str))
        except ValueError:
            pass
    return common.week_start(common.today())


def _eligible_engagements(user_id: int) -> list[Engagement]:
    """返回用户自己担任 manager 或被指派（engagement_staff）的 engagement"""
    assigned_ids = [
        row.engagement_id
        for row in EngagementStaff.query.filter_by(user_id=user_id).all()
    ]
    return (
        Engagement.query.filter(
            (Engagement.manager_id == user_id) | (Engagement.id.in_(assigned_ids))
        )
        .order_by(Engagement.code)
        .all()
    )


@bp.route("/")
@common.login_required
def index():
    me = common.current_user()
    my_sheets = (
        Timesheet.query.filter_by(user_id=me.id)
        .order_by(Timesheet.week_start.desc())
        .all()
    )
    current_week = common.week_start(common.today()).isoformat()
    return render_template(
        "timesheets/index.html",
        timesheets=my_sheets,
        current_week=current_week,
    )


@bp.route("/week", methods=["GET", "POST"])
@common.login_required
def edit_week():
    me = common.current_user()
    wk = _parse_week(request.args.get("week") or request.form.get("week_start"))
    week_days = [wk + timedelta(days=i) for i in range(7)]

    ts = Timesheet.query.filter_by(user_id=me.id, week_start=wk).first()
    if ts is None:
        ts = Timesheet(user_id=me.id, week_start=wk, status="draft")
        db.session.add(ts)
        db.session.commit()

    eligible = _eligible_engagements(me.id)
    eligible_ids = {e.id for e in eligible}
    editable = ts.status in ("draft", "rejected")

    if request.method == "POST":
        if not editable:
            flash("Only draft or rejected timesheets can be edited.", "danger")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        action = request.form.get("action")
        if action == "delete_entry":
            entry_id = request.form.get("entry_id", type=int)
            entry = db.session.get(TimesheetEntry, entry_id)
            if entry and entry.timesheet_id == ts.id:
                db.session.delete(entry)
                db.session.commit()
                flash("Entry removed.", "info")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        # 添加新 entry
        eng_id = request.form.get("engagement_id", type=int)
        work_date_str = request.form.get("work_date")
        hours = request.form.get("hours", type=float)
        description = (request.form.get("description") or "").strip()

        try:
            w_date = date.fromisoformat(work_date_str)
        except (TypeError, ValueError):
            flash("Invalid work date.", "danger")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        if eng_id not in eligible_ids:
            flash("You can only log hours on engagements assigned to you.", "danger")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        if not (wk <= w_date <= wk + timedelta(days=6)):
            flash("Work date must fall within the selected timesheet week.", "danger")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        if hours is None or hours <= 0 or hours > 24:
            flash("Hours must be greater than 0 and at most 24.", "danger")
            return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

        db.session.add(
            TimesheetEntry(
                timesheet_id=ts.id,
                engagement_id=eng_id,
                work_date=w_date,
                hours=hours,
                description=description,
            )
        )
        db.session.commit()
        flash("Timesheet entry added.", "success")
        return redirect(url_for("timesheets.edit_week", week=wk.isoformat()))

    total_hours = sum(e.hours for e in ts.entries)
    return render_template(
        "timesheets/edit_week.html",
        ts=ts,
        week_start=wk,
        week_days=week_days,
        eligible_engagements=eligible,
        editable=editable,
        total_hours=total_hours,
        default_date=common.today().isoformat()
        if wk <= common.today() <= wk + timedelta(days=6)
        else wk.isoformat(),
    )


@bp.route("/<int:ts_id>/submit", methods=["POST"])
@common.login_required
def submit(ts_id: int):
    me = common.current_user()
    ts = db.session.get(Timesheet, ts_id)

    if not ts or ts.user_id != me.id:
        flash("You can only submit your own timesheet.", "danger")
        return redirect(url_for("timesheets.index"))

    if ts.status not in ("draft", "rejected"):
        flash("This timesheet cannot be submitted in its current status.", "warning")
        return redirect(url_for("timesheets.edit_week", week=ts.week_start.isoformat()))

    if len(ts.entries) == 0:
        flash("Cannot submit an empty timesheet. Add at least one entry first.", "danger")
        return redirect(url_for("timesheets.edit_week", week=ts.week_start.isoformat()))

    ts.status = "submitted"
    ts.submitted_at = datetime.utcnow()
    db.session.commit()
    flash(f"Timesheet for week of {ts.week_start.isoformat()} submitted for review.", "success")
    return redirect(url_for("timesheets.index"))


@bp.route("/review")
@common.login_required
@common.role_required(*APPROVER_ROLES)
def review():
    me = common.current_user()
    pending = timesheets.list_awaiting_review()
    recent = (
        Timesheet.query.filter(Timesheet.status.in_(["approved", "rejected"]))
        .order_by(Timesheet.reviewed_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "timesheets/review.html",
        pending=pending,
        recent=recent,
        me=me,
    )


@bp.route("/<int:ts_id>/approve", methods=["POST"])
@common.login_required
@common.role_required(*APPROVER_ROLES)
def approve(ts_id: int):
    me = common.current_user()
    ts = db.session.get(Timesheet, ts_id)
    if not ts:
        flash("Timesheet not found.", "danger")
        return redirect(url_for("timesheets.review"))

    # 关键拦截：禁止 self-approval，即使直接发 POST 请求也拦下
    allowed, reason = timesheets.can_approve(me, ts)
    if not allowed:
        flash(reason, "danger")
        return redirect(url_for("timesheets.review"))

    ts.status = "approved"
    ts.reviewed_by_id = me.id
    ts.reviewed_at = datetime.utcnow()
    ts.review_comment = (request.form.get("review_comment") or "").strip()
    db.session.commit()

    flash(f"Approved timesheet #{ts.id} for {ts.user.name}.", "success")
    return redirect(url_for("timesheets.review"))


@bp.route("/<int:ts_id>/reject", methods=["POST"])
@common.login_required
@common.role_required(*APPROVER_ROLES)
def reject(ts_id: int):
    me = common.current_user()
    ts = db.session.get(Timesheet, ts_id)
    if not ts:
        flash("Timesheet not found.", "danger")
        return redirect(url_for("timesheets.review"))

    allowed, reason = timesheets.can_approve(me, ts)
    if not allowed:
        flash(reason, "danger")
        return redirect(url_for("timesheets.review"))

    ts.status = "rejected"
    ts.reviewed_by_id = me.id
    ts.reviewed_at = datetime.utcnow()
    ts.review_comment = (request.form.get("review_comment") or "Returned for revision").strip()
    db.session.commit()

    flash(f"Rejected timesheet #{ts.id} for {ts.user.name}.", "warning")
    return redirect(url_for("timesheets.review"))