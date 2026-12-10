"""Data model (PLAN.md section 6). Owner: A — nobody else edits this file.

Need a new field or table? Ask A in the group chat. After A changes this file,
everyone pulls and runs `python seed.py` to rebuild the database.
"""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint

db = SQLAlchemy()


def _now():
    return datetime.now()


def _fk(target):
    # No hard deletes in the prototype: block deleting a row that others still use.
    return db.ForeignKey(target, ondelete="RESTRICT")


# ---------------------------------------------------------------- 6.1 users
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True)
    role = db.Column(db.String(20), nullable=False)  # partner / manager / staff
    weekly_capacity_hours = db.Column(db.Float, nullable=False, default=40)
    cost_rate = db.Column(db.Float, nullable=False, default=0)  # RM per hour
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def is_approver(self):
        return self.role in ("partner", "manager")

    def __repr__(self):
        return f"<User {self.id} {self.name} ({self.role})>"


# -------------------------------------------------- 6.2 clients (lead + client)
class Client(db.Model):
    __tablename__ = "clients"

    id = db.Column(db.Integer, primary_key=True)
    stage = db.Column(db.String(10), nullable=False, default="lead")  # lead / client
    lead_status = db.Column(db.String(20), nullable=False, default="new")
    client_code = db.Column(db.String(10), unique=True)  # C0001, set on conversion
    company_name = db.Column(db.String(200), nullable=False)
    registration_no = db.Column(db.String(30))
    tax_file_no = db.Column(db.String(30))
    industry = db.Column(db.String(100))
    contact_name = db.Column(db.String(100))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    commencement_date = db.Column(db.Date)
    fye_month = db.Column(db.Integer)  # 1-12
    lead_source = db.Column(db.String(50))
    notes = db.Column(db.Text)
    created_by_id = db.Column(db.Integer, _fk("users.id"))
    created_at = db.Column(db.DateTime, nullable=False, default=_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_now, onupdate=_now)
    converted_at = db.Column(db.DateTime)
    converted_by_id = db.Column(db.Integer, _fk("users.id"))

    created_by = db.relationship("User", foreign_keys=[created_by_id])
    converted_by = db.relationship("User", foreign_keys=[converted_by_id])
    engagements = db.relationship(
        "Engagement", back_populates="client", order_by="Engagement.deadline"
    )
    tax_deadlines = db.relationship(
        "TaxDeadline", back_populates="client", order_by="TaxDeadline.due_date"
    )

    __table_args__ = (
        CheckConstraint("stage IN ('lead','client')", name="ck_clients_stage"),
        CheckConstraint("fye_month IS NULL OR (fye_month BETWEEN 1 AND 12)", name="ck_clients_fye"),
    )

    @property
    def display_name(self):
        return f"{self.client_code} – {self.company_name}" if self.client_code else self.company_name

    def __repr__(self):
        return f"<Client {self.id} {self.company_name} [{self.stage}]>"


# ---------------------------------------------------------- 6.3 engagements
class Engagement(db.Model):
    __tablename__ = "engagements"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True)  # E0001
    client_id = db.Column(db.Integer, _fk("clients.id"), nullable=False)
    type = db.Column(db.String(10), nullable=False)  # audit / tax
    title = db.Column(db.String(200))
    financial_year = db.Column(db.Integer)
    manager_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    deadline = db.Column(db.Date, nullable=False)
    budgeted_hours = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="planned")
    created_at = db.Column(db.DateTime, nullable=False, default=_now)

    client = db.relationship("Client", back_populates="engagements")
    manager = db.relationship("User", foreign_keys=[manager_id])
    staff_links = db.relationship("EngagementStaff", back_populates="engagement")
    staff = db.relationship(
        "User", secondary="engagement_staff", viewonly=True, order_by="User.name"
    )
    allocations = db.relationship("Allocation", back_populates="engagement")
    timesheet_entries = db.relationship("TimesheetEntry", back_populates="engagement")
    tax_deadlines = db.relationship("TaxDeadline", back_populates="engagement")

    __table_args__ = (
        CheckConstraint("budgeted_hours > 0", name="ck_engagements_budget"),
        CheckConstraint("deadline >= start_date", name="ck_engagements_dates"),
    )

    def __repr__(self):
        return f"<Engagement {self.code} {self.type} {self.status}>"


# ------------------------------------------------------ 6.4 engagement_staff
class EngagementStaff(db.Model):
    __tablename__ = "engagement_staff"

    id = db.Column(db.Integer, primary_key=True)
    engagement_id = db.Column(db.Integer, _fk("engagements.id"), nullable=False)
    user_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    assigned_at = db.Column(db.DateTime, nullable=False, default=_now)

    engagement = db.relationship("Engagement", back_populates="staff_links")
    user = db.relationship("User")

    __table_args__ = (UniqueConstraint("engagement_id", "user_id", name="uq_engagement_staff"),)


# ---------------------------------------------------------- 6.5 availability
class Availability(db.Model):
    __tablename__ = "availability"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    week_start = db.Column(db.Date, nullable=False)  # Monday
    available_hours = db.Column(db.Float, nullable=False)
    note = db.Column(db.String(200))

    user = db.relationship("User")

    __table_args__ = (UniqueConstraint("user_id", "week_start", name="uq_availability"),)


# ----------------------------------------------------------- 6.6 allocations
class Allocation(db.Model):
    __tablename__ = "allocations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    engagement_id = db.Column(db.Integer, _fk("engagements.id"), nullable=False)
    week_start = db.Column(db.Date, nullable=False)  # Monday
    hours = db.Column(db.Float, nullable=False)
    created_by_id = db.Column(db.Integer, _fk("users.id"))

    user = db.relationship("User", foreign_keys=[user_id])
    engagement = db.relationship("Engagement", back_populates="allocations")
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    __table_args__ = (
        UniqueConstraint("user_id", "engagement_id", "week_start", name="uq_allocation"),
        CheckConstraint("hours > 0", name="ck_allocations_hours"),
    )


# ------------------------------------------------------------ 6.7 timesheets
class Timesheet(db.Model):
    __tablename__ = "timesheets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    week_start = db.Column(db.Date, nullable=False)  # Monday
    status = db.Column(db.String(20), nullable=False, default="draft")
    submitted_at = db.Column(db.DateTime)
    reviewed_by_id = db.Column(db.Integer, _fk("users.id"))
    reviewed_at = db.Column(db.DateTime)
    review_comment = db.Column(db.String(300))

    user = db.relationship("User", foreign_keys=[user_id])
    reviewed_by = db.relationship("User", foreign_keys=[reviewed_by_id])
    entries = db.relationship(
        "TimesheetEntry", back_populates="timesheet", order_by="TimesheetEntry.work_date",
        cascade="all, delete-orphan",
    )

    __table_args__ = (UniqueConstraint("user_id", "week_start", name="uq_timesheet_week"),)

    @property
    def total_hours(self):
        return sum(e.hours for e in self.entries)


# ---------------------------------------------------- 6.8 timesheet_entries
class TimesheetEntry(db.Model):
    __tablename__ = "timesheet_entries"

    id = db.Column(db.Integer, primary_key=True)
    timesheet_id = db.Column(db.Integer, db.ForeignKey("timesheets.id", ondelete="CASCADE"), nullable=False)
    engagement_id = db.Column(db.Integer, _fk("engagements.id"), nullable=False)
    work_date = db.Column(db.Date, nullable=False)
    hours = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(300))

    timesheet = db.relationship("Timesheet", back_populates="entries")
    engagement = db.relationship("Engagement", back_populates="timesheet_entries")

    __table_args__ = (CheckConstraint("hours > 0 AND hours <= 24", name="ck_entry_hours"),)


# ------------------------------------------------------------- 6.9 tax_rules
class TaxRule(db.Model):
    __tablename__ = "tax_rules"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    base_date_type = db.Column(db.String(30), nullable=False)  # commencement_date / basis_period_start
    offset_months = db.Column(db.Integer, nullable=False, default=0)
    offset_days = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


# -------------------------------------------------------- 6.10 tax_deadlines
class TaxDeadline(db.Model):
    __tablename__ = "tax_deadlines"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, _fk("clients.id"), nullable=False)
    engagement_id = db.Column(db.Integer, _fk("engagements.id"))
    rule_id = db.Column(db.Integer, _fk("tax_rules.id"))
    title = db.Column(db.String(200), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    responsible_user_id = db.Column(db.Integer, _fk("users.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    completed_at = db.Column(db.DateTime)
    completed_by_id = db.Column(db.Integer, _fk("users.id"))
    evidence_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=_now)

    client = db.relationship("Client", back_populates="tax_deadlines")
    engagement = db.relationship("Engagement", back_populates="tax_deadlines")
    rule = db.relationship("TaxRule")
    responsible = db.relationship("User", foreign_keys=[responsible_user_id])
    completed_by = db.relationship("User", foreign_keys=[completed_by_id])
