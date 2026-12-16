"""Tax-deadline register: business logic (owner: C).

Interface contract: PLAN.md §8.6. Function names, parameters and return
values must not change, other modules (dashboard, engagements) call them.

All tax date rules are SIMULATED and UNVERIFIED (see constants.UNVERIFIED_LABEL).
They are stored in the tax_rules table so they can be changed without code.
"""
import calendar
from datetime import date, datetime, timedelta

from app.constants import APPROVER_ROLES, UPCOMING_DAYS
# ASSUMPTION: A's models.py exposes `db` (the Flask-SQLAlchemy instance).
# If A puts `db` somewhere else (e.g. app/__init__.py or app/extensions.py),
# change only this import line.
from app.models import db, Client, Engagement, TaxDeadline, TaxRule, User
from app.services.common import today


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------
def add_months(d: date, months: int) -> date:
    """Add (or subtract) whole months. The day is clamped to the month's end,
    e.g. 31 Jan + 1 month = 28/29 Feb."""
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last_day))


def basis_period_start(client: Client, year: int) -> date:
    """First day of the basis period for `year` (PLAN §8.6).

    fye_month == 12 -> 1 Jan of `year`
    otherwise       -> 1st of the month after FYE, in `year - 1`
    Returns None if the client has no fye_month (caller handles it).
    """
    fye = getattr(client, "fye_month", None)
    if not fye:
        return None
    if fye == 12:
        return date(year, 1, 1)
    return date(year - 1, fye + 1, 1)


def calculate_due_date(rule: TaxRule, client: Client, year: int):
    """Base date + offset_months + offset_days. None if the base date is missing."""
    if rule.base_date_type == "commencement_date":
        base = getattr(client, "commencement_date", None)
    elif rule.base_date_type == "basis_period_start":
        base = basis_period_start(client, year)
    else:
        base = None
    if base is None:
        return None
    due = add_months(base, rule.offset_months or 0)
    return due + timedelta(days=rule.offset_days or 0)


# ---------------------------------------------------------------------------
# Queries (used by tax pages and by E's dashboard)
# ---------------------------------------------------------------------------
def list_upcoming(days=UPCOMING_DAYS):
    """Pending deadlines with today() <= due_date <= today() + days."""
    t = today()
    return (TaxDeadline.query
            .filter(TaxDeadline.status == "pending",
                    TaxDeadline.due_date >= t,
                    TaxDeadline.due_date <= t + timedelta(days=days))
            .order_by(TaxDeadline.due_date).all())


def list_overdue():
    """Pending deadlines with due_date < today()."""
    return (TaxDeadline.query
            .filter(TaxDeadline.status == "pending",
                    TaxDeadline.due_date < today())
            .order_by(TaxDeadline.due_date).all())


def list_later(days=UPCOMING_DAYS):
    """Pending deadlines more than `days` away (so nothing is hidden on the list page)."""
    return (TaxDeadline.query
            .filter(TaxDeadline.status == "pending",
                    TaxDeadline.due_date > today() + timedelta(days=days))
            .order_by(TaxDeadline.due_date).all())


def list_completed():
    return (TaxDeadline.query.filter(TaxDeadline.status == "completed")
            .order_by(TaxDeadline.completed_at.desc()).all())


def deadline_state(d: TaxDeadline) -> str:
    """'completed' / 'overdue' / 'upcoming' / 'later', used for colour coding."""
    if d.status == "completed":
        return "completed"
    if d.due_date < today():
        return "overdue"
    if d.due_date <= today() + timedelta(days=UPCOMING_DAYS):
        return "upcoming"
    return "later"


def days_until(d: TaxDeadline) -> int:
    return (d.due_date - today()).days


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def can_complete(user: User, d: TaxDeadline) -> bool:
    """PLAN §8.8: the responsible employee, or any manager/partner."""
    if user is None:
        return False
    return user.id == d.responsible_user_id or user.role in APPROVER_ROLES


def create_deadline(client_id, title, due_date, responsible_user_id,
                    rule_id=None, engagement_id=None) -> TaxDeadline:
    """Validate and insert a deadline. Raises ValueError with a readable message."""
    client = db.session.get(Client, client_id) if client_id else None
    if client is None or client.stage != "client":
        raise ValueError("Please choose an existing client (leads cannot have tax deadlines).")
    if not title or not title.strip():
        raise ValueError("Title is required.")
    if not isinstance(due_date, date):
        raise ValueError("Due date is required.")
    responsible = db.session.get(User, responsible_user_id) if responsible_user_id else None
    if responsible is None or not responsible.is_active:
        raise ValueError("Please choose an active responsible employee.")
    if rule_id is not None and db.session.get(TaxRule, rule_id) is None:
        raise ValueError("Unknown tax rule.")
    if engagement_id is not None:
        eng = db.session.get(Engagement, engagement_id)
        if eng is None or eng.client_id != client.id:
            raise ValueError("The linked engagement must belong to the same client.")

    d = TaxDeadline(client_id=client.id, title=title.strip(), due_date=due_date,
                    responsible_user_id=responsible.id, rule_id=rule_id,
                    engagement_id=engagement_id, status="pending")
    if hasattr(TaxDeadline, "created_at"):
        d.created_at = datetime.now()
    db.session.add(d)
    db.session.commit()
    return d


def mark_completed(deadline_id, user_id, evidence_note) -> None:
    """Mark a deadline completed. evidence_note is mandatory (TX-04).
    Permission (can_complete) is checked by the route before calling this."""
    if evidence_note is None or not str(evidence_note).strip():
        raise ValueError("Completion evidence is required (e.g. a submission reference number).")
    d = db.session.get(TaxDeadline, deadline_id)
    if d is None:
        raise ValueError("Tax deadline not found.")
    if d.status == "completed":
        raise ValueError("This deadline is already completed.")
    d.status = "completed"
    d.completed_at = datetime.now()
    d.completed_by_id = user_id
    d.evidence_note = str(evidence_note).strip()
    db.session.commit()


def update_rule(rule_id, offset_months, offset_days, is_active,
                name=None, description=None) -> TaxRule:
    """Edit a configurable rule (TX-05). Raises ValueError on bad input."""
    rule = db.session.get(TaxRule, rule_id)
    if rule is None:
        raise ValueError("Tax rule not found.")
    try:
        months = int(offset_months)
        days = int(offset_days)
    except (TypeError, ValueError):
        raise ValueError("Offsets must be whole numbers (they may be negative).")
    # ASSUMPTION: +/- 10 years and +/- 366 days are enough for any prototype rule.
    if not -120 <= months <= 120 or not -366 <= days <= 366:
        raise ValueError("Offset out of range (months -120..120, days -366..366).")
    rule.offset_months = months
    rule.offset_days = days
    rule.is_active = bool(is_active)
    if name is not None and name.strip():
        rule.name = name.strip()
    if description is not None:
        rule.description = description.strip()
    db.session.commit()
    return rule
