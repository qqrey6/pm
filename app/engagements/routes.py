from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from app import db
from app.models import Engagement, Client, User
from app.constants import ENGAGEMENT_TYPES, ENGAGEMENT_STATUSES
from app.services import common, clients as client_service, engagements as eng_service

bp = Blueprint("engagements", __name__, url_prefix="/engagements")


def _parse_date(date_str: str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None


@bp.route("/")
@common.login_required
def index():
    status_filter = request.args.get("status", "").strip()
    flag_filter = request.args.get("flag", "").strip()  # overdue | over_budget

    query = Engagement.query.order_by(Engagement.id.desc())
    if status_filter in ENGAGEMENT_STATUSES:
        query = query.filter_by(status=status_filter)

    all_items = query.all()
    rows = []
    for e in all_items:
        overdue = eng_service.is_overdue(e)
        over_budget = eng_service.is_over_budget(e)
        if flag_filter == "overdue" and not overdue:
            continue
        if flag_filter == "over_budget" and not over_budget:
            continue
        summary = eng_service.get_hours_summary(e)
        rows.append({
            "engagement": e,
            "is_overdue": overdue,
            "is_over_budget": over_budget,
            "actual_hours": summary["actual_hours"],
            "variance_hours": summary["variance_hours"],
        })

    return render_template(
        "engagements/index.html",
        rows=rows,
        status_filter=status_filter,
        flag_filter=flag_filter,
        statuses=ENGAGEMENT_STATUSES,
    )


@bp.route("/new", methods=["GET", "POST"])
@common.login_required
@common.role_required("manager", "partner")
def new():
    clients = client_service.list_clients(stage="client")
    managers = User.query.filter(
        User.is_active.is_(True),
        User.role.in_(["manager", "partner"])
    ).order_by(User.name).all()
    staff_users = User.query.filter_by(is_active=True).order_by(User.name).all()

    preselected_client_id = request.args.get("client_id", type=int)

    if request.method == "POST":
        client_id = request.form.get("client_id", type=int)
        eng_type = request.form.get("type", "").strip()
        title = request.form.get("title", "").strip()
        financial_year = request.form.get("financial_year", type=int)
        manager_id = request.form.get("manager_id", type=int)
        start_date = _parse_date(request.form.get("start_date", ""))
        deadline = _parse_date(request.form.get("deadline", ""))
        budgeted_hours = request.form.get("budgeted_hours", type=float)
        status = request.form.get("status", "planned").strip()
        staff_ids = request.form.getlist("staff_ids", type=int)

        client = db.session.get(Client, client_id) if client_id else None
        manager = db.session.get(User, manager_id) if manager_id else None

        # 服务器端校验
        if not client or client.stage != "client":
            flash("Please select a valid converted client.", "danger")
        elif eng_type not in ENGAGEMENT_TYPES:
            flash("Invalid engagement type.", "danger")
        elif not title or not financial_year:
            flash("Title and financial year are required.", "danger")
        elif not manager or manager.role not in ("manager", "partner"):
            flash("Assigned manager must have role 'manager' or 'partner'.", "danger")
        elif not start_date or not deadline or deadline < start_date:
            flash("Deadline must be on or after start date.", "danger")
        elif not budgeted_hours or budgeted_hours <= 0:
            flash("Budgeted hours must be greater than 0.", "danger")
        elif status not in ENGAGEMENT_STATUSES:
            flash("Invalid engagement status.", "danger")
        else:
            engagement = Engagement(
                code=eng_service.generate_engagement_code(),
                client_id=client.id,
                type=eng_type,
                title=title,
                financial_year=financial_year,
                manager_id=manager.id,
                start_date=start_date,
                deadline=deadline,
                budgeted_hours=budgeted_hours,
                status=status,
            )
            db.session.add(engagement)
            db.session.commit()

            for uid in staff_ids:
                eng_service.assign_staff(engagement.id, uid)

            flash(f"Engagement {engagement.code} created.", "success")
            return redirect(url_for("engagements.detail", engagement_id=engagement.id))

        preselected_client_id = client_id

    return render_template(
        "engagements/form.html",
        mode="new",
        engagement=None,
        clients=clients,
        managers=managers,
        staff_users=staff_users,
        preselected_client_id=preselected_client_id,
        types=ENGAGEMENT_TYPES,
        statuses=ENGAGEMENT_STATUSES,
        default_date=common.today().isoformat(),
    )


@bp.route("/<int:engagement_id>")
@common.login_required
def detail(engagement_id: int):
    engagement = db.session.get(Engagement, engagement_id)
    if not engagement:
        abort(404)

    summary = eng_service.get_hours_summary(engagement)
    is_overdue = eng_service.is_overdue(engagement)
    is_over_budget = eng_service.is_over_budget(engagement)

    assigned_ids = {u.id for u in engagement.staff}
    available_users = [
        u for u in User.query.filter_by(is_active=True).order_by(User.name).all()
        if u.id not in assigned_ids
    ]

    # 关联该客户的 tax deadlines（优先展示关联当前 engagement 或该客户的所有 deadline）
    related_deadlines = [
        d for d in engagement.client.tax_deadlines
        if d.engagement_id is None or d.engagement_id == engagement.id
    ]

    return render_template(
        "engagements/detail.html",
        engagement=engagement,
        summary=summary,
        is_overdue=is_overdue,
        is_over_budget=is_over_budget,
        available_users=available_users,
        related_deadlines=related_deadlines,
    )


@bp.route("/<int:engagement_id>/edit", methods=["GET", "POST"])
@common.login_required
@common.role_required("manager", "partner")
def edit(engagement_id: int):
    engagement = db.session.get(Engagement, engagement_id)
    if not engagement:
        abort(404)

    clients = client_service.list_clients(stage="client")
    managers = User.query.filter(
        User.is_active.is_(True),
        User.role.in_(["manager", "partner"])
    ).order_by(User.name).all()

    if request.method == "POST":
        client_id = request.form.get("client_id", type=int)
        eng_type = request.form.get("type", "").strip()
        title = request.form.get("title", "").strip()
        financial_year = request.form.get("financial_year", type=int)
        manager_id = request.form.get("manager_id", type=int)
        start_date = _parse_date(request.form.get("start_date", ""))
        deadline = _parse_date(request.form.get("deadline", ""))
        budgeted_hours = request.form.get("budgeted_hours", type=float)
        status = request.form.get("status", "").strip()

        client = db.session.get(Client, client_id) if client_id else None
        manager = db.session.get(User, manager_id) if manager_id else None

        if not client or client.stage != "client":
            flash("Please select a valid converted client.", "danger")
        elif eng_type not in ENGAGEMENT_TYPES:
            flash("Invalid engagement type.", "danger")
        elif not title or not financial_year:
            flash("Title and financial year are required.", "danger")
        elif not manager or manager.role not in ("manager", "partner"):
            flash("Assigned manager must have role 'manager' or 'partner'.", "danger")
        elif not start_date or not deadline or deadline < start_date:
            flash("Deadline must be on or after start date.", "danger")
        elif not budgeted_hours or budgeted_hours <= 0:
            flash("Budgeted hours must be greater than 0.", "danger")
        elif status not in ENGAGEMENT_STATUSES:
            flash("Invalid engagement status.", "danger")
        else:
            engagement.client_id = client.id
            engagement.type = eng_type
            engagement.title = title
            engagement.financial_year = financial_year
            engagement.manager_id = manager.id
            engagement.start_date = start_date
            engagement.deadline = deadline
            engagement.budgeted_hours = budgeted_hours
            engagement.status = status
            db.session.commit()

            flash(f"Engagement {engagement.code} updated.", "success")
            return redirect(url_for("engagements.detail", engagement_id=engagement.id))

    return render_template(
        "engagements/form.html",
        mode="edit",
        engagement=engagement,
        clients=clients,
        managers=managers,
        staff_users=[],
        preselected_client_id=engagement.client_id,
        types=ENGAGEMENT_TYPES,
        statuses=ENGAGEMENT_STATUSES,
        default_date=engagement.start_date.isoformat(),
    )


@bp.route("/<int:engagement_id>/staff", methods=["POST"])
@common.login_required
@common.role_required("manager", "partner")
def assign(engagement_id: int):
    engagement = db.session.get(Engagement, engagement_id)
    if not engagement:
        abort(404)

    user_id = request.form.get("user_id", type=int)
    user = db.session.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        flash("Invalid active staff member selected.", "danger")
    else:
        eng_service.assign_staff(engagement.id, user.id)
        flash(f"{user.name} assigned to {engagement.code}.", "success")

    return redirect(url_for("engagements.detail", engagement_id=engagement.id))


@bp.route("/<int:engagement_id>/staff/<int:user_id>/remove", methods=["POST"])
@common.login_required
@common.role_required("manager", "partner")
def unassign(engagement_id: int, user_id: int):
    engagement = db.session.get(Engagement, engagement_id)
    if not engagement:
        abort(404)

    eng_service.unassign_staff(engagement.id, user_id)
    flash("Staff member removed from engagement.", "info")
    return redirect(url_for("engagements.detail", engagement_id=engagement.id))
