"""Tax-deadline register: pages (owner: C). Blueprint "tax".

Endpoints (PLAN §9, names must not change):
  tax.index      GET       /tax/?filter=upcoming|overdue|completed
  tax.new        GET/POST  /tax/new?client_id=
  tax.detail     GET       /tax/<deadline_id>
  tax.complete   POST      /tax/<deadline_id>/complete
  tax.rules      GET       /tax/rules
  tax.edit_rule  GET/POST  /tax/rules/<rule_id>/edit

All permission checks are done here on the server (PLAN §0 rule 8, §8.8).
"""
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.constants import APPROVER_ROLES, UNVERIFIED_LABEL, UPCOMING_DAYS
from app.models import db, Engagement, TaxDeadline, TaxRule, User
from app.services import tax as tax_service
from app.services.clients import list_clients
from app.services.common import current_user, login_required, role_required, today

# A's create_app() imports `bp` from this file and registers it at /tax.
bp = Blueprint("tax", __name__)  # A registers it with url_prefix="/tax"


@bp.app_context_processor
def _tax_template_helpers():
    # Lets every tax template call deadline_state(d) / days_until(d).
    return {
        "deadline_state": tax_service.deadline_state,
        "days_until": tax_service.days_until,
        "UNVERIFIED_LABEL": UNVERIFIED_LABEL,
    }


def _parse_int(value):
    try:
        return int(value) if value not in (None, "") else None
    except ValueError:
        return None


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
@bp.route("/")
@login_required
def index():
    flt = request.args.get("filter", "")
    sections = {
        "overdue": ("Overdue", tax_service.list_overdue()),
        "upcoming": (f"Upcoming (next {UPCOMING_DAYS} days)", tax_service.list_upcoming()),
        "later": ("Later", tax_service.list_later()),
        "completed": ("Completed", tax_service.list_completed()),
    }
    if flt in ("overdue", "upcoming", "later", "completed"):
        shown = [(flt, *sections[flt])]
    else:
        flt = ""
        shown = [(k, *v) for k, v in sections.items()]
    counts = {k: len(v[1]) for k, v in sections.items()}
    return render_template("tax/index.html", shown=shown, flt=flt, counts=counts,
                           today=today())


# ---------------------------------------------------------------------------
# New deadline
# ---------------------------------------------------------------------------
@bp.route("/new", methods=["GET", "POST"])
@login_required
@role_required(*APPROVER_ROLES)
def new():
    src = request.form if request.method == "POST" else request.args
    clients = list_clients(stage="client")          # single-source: dropdown only
    rules = TaxRule.query.filter_by(is_active=True).order_by(TaxRule.code).all()
    users = User.query.filter_by(is_active=True).order_by(User.name).all()

    form = {
        "client_id": _parse_int(src.get("client_id")),
        "rule_id": _parse_int(src.get("rule_id")),
        "year": _parse_int(src.get("year")) or today().year + 1,
        "title": src.get("title", ""),
        "due_date": src.get("due_date", ""),
        "responsible_user_id": _parse_int(src.get("responsible_user_id")),
        "engagement_id": _parse_int(src.get("engagement_id")),
    }
    client = next((c for c in clients if c.id == form["client_id"]), None)
    rule = next((r for r in rules if r.id == form["rule_id"]), None)
    if client is not None:
        engagements = (Engagement.query.filter_by(client_id=client.id)
                       .order_by(Engagement.code).all())
    else:
        engagements = []

    if request.method == "POST" and "save" in request.form:
        try:
            due = _parse_date(form["due_date"])
            if due is None:
                raise ValueError("Please enter a valid due date (or click Calculate).")
            d = tax_service.create_deadline(
                client_id=form["client_id"], title=form["title"], due_date=due,
                responsible_user_id=form["responsible_user_id"],
                rule_id=form["rule_id"], engagement_id=form["engagement_id"])
        except ValueError as e:
            flash(str(e), "danger")
        else:
            flash(f"Tax deadline '{d.title}' added (due {d.due_date:%d %b %Y}).", "success")
            return redirect(url_for("tax.detail", deadline_id=d.id))

    # "Calculate" button (or first load with a rule chosen): pre-fill from the rule.
    calc_note = None
    if rule is not None and client is not None and (
            "calculate" in src or not form["due_date"]):
        due = tax_service.calculate_due_date(rule, client, form["year"])
        if due is None:
            missing = ("commencement date" if rule.base_date_type == "commencement_date"
                       else "financial year-end month")
            calc_note = (f"Cannot calculate: the client record has no {missing}. "
                         "Ask A's client page to fill it in, or type the date manually.")
        else:
            form["due_date"] = due.isoformat()
            calc_note = f"Due date calculated from rule {rule.code} (unverified). You can still change it."
        if not form["title"]:
            form["title"] = f"{rule.name} – {client.company_name}"

    return render_template("tax/new.html", form=form, clients=clients, rules=rules,
                           users=users, engagements=engagements, client=client,
                           rule=rule, calc_note=calc_note)


# ---------------------------------------------------------------------------
# Detail + complete
# ---------------------------------------------------------------------------
@bp.route("/<int:deadline_id>")
@login_required
def detail(deadline_id):
    d = db.session.get(TaxDeadline, deadline_id) or abort(404)
    return render_template("tax/detail.html", d=d,
                           can_complete=tax_service.can_complete(current_user(), d))


@bp.route("/<int:deadline_id>/complete", methods=["POST"])
@login_required
def complete(deadline_id):
    d = db.session.get(TaxDeadline, deadline_id) or abort(404)
    user = current_user()
    if not tax_service.can_complete(user, d):          # server-side check (TX-04, NF-02)
        flash("Only the responsible employee or a manager/partner can complete this deadline.",
              "danger")
        return redirect(url_for("tax.detail", deadline_id=d.id))
    try:
        tax_service.mark_completed(d.id, user.id, request.form.get("evidence_note", ""))
    except ValueError as e:
        flash(str(e), "danger")
    else:
        flash("Deadline marked as completed. Evidence recorded.", "success")
    return redirect(url_for("tax.detail", deadline_id=d.id))


# ---------------------------------------------------------------------------
# Configurable rules (TX-05)
# ---------------------------------------------------------------------------
@bp.route("/rules")
@login_required
def rules():
    all_rules = TaxRule.query.order_by(TaxRule.code).all()
    user = current_user()
    return render_template("tax/rules.html", rules=all_rules,
                           can_edit=user is not None and user.role in APPROVER_ROLES)


@bp.route("/rules/<int:rule_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(*APPROVER_ROLES)
def edit_rule(rule_id):
    rule = db.session.get(TaxRule, rule_id) or abort(404)
    if request.method == "POST":
        try:
            tax_service.update_rule(
                rule.id,
                offset_months=request.form.get("offset_months"),
                offset_days=request.form.get("offset_days"),
                is_active=request.form.get("is_active") == "on",
                name=request.form.get("name"),
                description=request.form.get("description"))
        except ValueError as e:
            flash(str(e), "danger")
        else:
            flash(f"Rule {rule.code} updated. New deadlines will use the new offsets; "
                  "existing deadlines keep their saved dates.", "success")
            return redirect(url_for("tax.rules"))
    return render_template("tax/edit_rule.html", rule=rule)
