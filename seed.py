"""Rebuild the database with synthetic seed data (PLAN.md section 12). Owner: A.

    python seed.py

Deletes instance/auditflow.db and recreates it. All dates are relative to
common.today(), so the demo behaves the same whichever day it runs.
Meranti Components is NOT seeded: it is created live in the demo.
Need extra seed data for your module? Tell A.
"""
from datetime import datetime, time, timedelta

from app import create_app
from app.models import (
    Allocation, Client, Engagement, EngagementStaff, TaxDeadline, TaxRule, Timesheet,
    TimesheetEntry, User, db,
)
from app.services.common import today, week_start


def _at(d, hour=9):
    return datetime.combine(d, time(hour))


def _spread(total, monday):
    """Split hours over Monday-Friday in 0.5h steps: 22h -> 4.5, 4.5, 4.5, 4.5, 4."""
    units = round(total * 2)
    base, extra = divmod(units, 5)
    for i in range(5):
        hours = (base + (1 if i < extra else 0)) / 2
        if hours:
            yield monday + timedelta(days=i), hours


def seed_all():
    T = today()
    W0 = week_start(T)

    def week(n):  # Monday n weeks from this week (negative = past)
        return W0 + timedelta(weeks=n)

    # ---------------------------------------------------------------- users
    users = {
        "tan": User(name="Tan Boon Keat", email="boonkeat@auditflow.example", role="partner",
                    weekly_capacity_hours=40, cost_rate=300),
        "nurul": User(name="Nurul Aisyah binti Rahman", email="nurul@auditflow.example", role="manager",
                      weekly_capacity_hours=40, cost_rate=150),
        "rajesh": User(name="Rajesh a/l Kumar", email="rajesh@auditflow.example", role="manager",
                       weekly_capacity_hours=40, cost_rate=150),
        "lee": User(name="Lee Mei Ling", email="meiling@auditflow.example", role="staff",
                    weekly_capacity_hours=40, cost_rate=60),
        "ahmad": User(name="Ahmad Faiz bin Ismail", email="ahmad@auditflow.example", role="staff",
                      weekly_capacity_hours=40, cost_rate=60),
        "wong": User(name="Wong Jia Hui", email="jiahui@auditflow.example", role="staff",
                     weekly_capacity_hours=40, cost_rate=60),
    }
    db.session.add_all(users.values())
    db.session.flush()
    u = users

    # ------------------------------------------------------ clients and leads
    sinar = Client(
        stage="client", lead_status="converted", client_code="C0001",
        company_name="Sinar Harapan Trading Sdn. Bhd.", registration_no="201901000111",
        tax_file_no="C 2019000111-01", industry="Wholesale trading",
        contact_name="Hafiz Rahman", contact_email="hafiz@sinarharapan.example",
        contact_phone="03-1111 2222", address="12 Jalan Perdagangan, 47301 Petaling Jaya, Selangor",
        commencement_date=datetime(2019, 3, 1).date(), fye_month=12, lead_source="referral",
        created_by_id=u["tan"].id, created_at=_at(T - timedelta(days=400)),
        converted_at=_at(T - timedelta(days=380)), converted_by_id=u["tan"].id,
    )
    kenanga = Client(
        stage="client", lead_status="converted", client_code="C0002",
        company_name="Kenanga Logistics Sdn. Bhd.", registration_no="201501000222",
        tax_file_no="C 2015000222-02", industry="Logistics",
        contact_name="Michelle Tan", contact_email="michelle@kenangalogistics.example",
        contact_phone="07-333 4444", address="8 Jalan Gudang, 81200 Johor Bahru, Johor",
        commencement_date=datetime(2015, 7, 1).date(), fye_month=6, lead_source="website",
        created_by_id=u["nurul"].id, created_at=_at(T - timedelta(days=700)),
        converted_at=_at(T - timedelta(days=690)), converted_by_id=u["nurul"].id,
    )
    pelangi = Client(
        stage="lead", lead_status="contacted", company_name="Pelangi Foods Sdn. Bhd.",
        industry="Food manufacturing", contact_name="Kumar Selvam",
        contact_email="kumar@pelangifoods.example", contact_phone="04-555 6666",
        lead_source="event", created_by_id=u["rajesh"].id, created_at=_at(T - timedelta(days=12)),
    )
    bukit = Client(
        stage="lead", lead_status="new", company_name="Bukit Jalil Engineering Sdn. Bhd.",
        industry="Engineering", contact_name="Daniel Ong",
        contact_email="daniel@bjengineering.example", lead_source="walk-in",
        created_by_id=u["nurul"].id, created_at=_at(T - timedelta(days=3)),
    )
    db.session.add_all([sinar, kenanga, pelangi, bukit])
    db.session.flush()

    # ------------------------------------------------------------ engagements
    def engagement(code, client, type_, title, fy, manager, start, deadline, budget, status, staff):
        e = Engagement(code=code, client_id=client.id, type=type_, title=title, financial_year=fy,
                       manager_id=manager.id, start_date=start, deadline=deadline,
                       budgeted_hours=budget, status=status, created_at=_at(start))
        db.session.add(e)
        db.session.flush()
        for person in staff:
            db.session.add(EngagementStaff(engagement_id=e.id, user_id=person.id, assigned_at=_at(start)))
        return e

    e1 = engagement("E0001", sinar, "audit", "Statutory audit FY2025", 2025, u["nurul"],
                    T - timedelta(days=60), T + timedelta(days=20), 100, "in_progress", [u["lee"], u["ahmad"]])
    e2 = engagement("E0002", kenanga, "tax", "Tax computation YA2025", 2025, u["rajesh"],
                    T - timedelta(days=90), T - timedelta(days=5), 40, "in_progress", [u["wong"]])
    e3 = engagement("E0003", sinar, "tax", "Tax computation YA2026", 2026, u["rajesh"],
                    T + timedelta(days=7), T + timedelta(days=90), 30, "planned", [u["ahmad"]])
    e4 = engagement("E0004", kenanga, "audit", "Statutory audit FY2025", 2025, u["nurul"],
                    T - timedelta(days=45), T + timedelta(days=10), 80, "under_review", [u["wong"]])

    # --------------------------------------------------- allocations (this week)
    for person, eng, hours in [
        (u["lee"], e1, 36),     # + 10h in the demo -> 46h / 40h, over-allocated
        (u["ahmad"], e1, 20),
        (u["ahmad"], e3, 10),
        (u["wong"], e2, 25),
    ]:
        db.session.add(Allocation(user_id=person.id, engagement_id=eng.id, week_start=W0,
                                  hours=hours, created_by_id=eng.manager_id))

    # ------------------------------------------------------------ timesheets
    # Approved hours give these actuals: E0001 112h (over its 100h budget),
    # E0002 20h, E0004 70h.
    approved = [
        # (user, weeks ago, engagement, hours)
        ("lee", -4, e1, 25), ("lee", -3, e1, 25), ("lee", -2, e1, 25), ("lee", -1, e1, 15),
        ("ahmad", -4, e1, 8), ("ahmad", -3, e1, 7), ("ahmad", -2, e1, 7),
        ("wong", -4, e2, 10), ("wong", -3, e2, 10),
        ("wong", -4, e4, 20), ("wong", -3, e4, 20), ("wong", -2, e4, 15), ("wong", -1, e4, 15),
    ]
    sheets = {}

    def sheet(key, n, status):
        if (key, n) not in sheets:
            monday = week(n)
            ts = Timesheet(user_id=u[key].id, week_start=monday, status=status,
                           submitted_at=_at(monday + timedelta(days=4), 17))
            if status == "approved":
                ts.reviewed_by_id = u["nurul"].id if key != "nurul" else u["tan"].id
                ts.reviewed_at = _at(monday + timedelta(days=7), 10)
            db.session.add(ts)
            db.session.flush()
            sheets[(key, n)] = ts
        return sheets[(key, n)]

    for key, n, eng, hours in approved:
        ts = sheet(key, n, "approved")
        for work_date, h in _spread(hours, week(n)):
            db.session.add(TimesheetEntry(timesheet_id=ts.id, engagement_id=eng.id, work_date=work_date,
                                          hours=h, description=f"{eng.title} fieldwork"))

    # Waiting for manager review. Nurul's own sheet is there to test self-approval.
    for key, eng, hours, desc in [
        ("ahmad", e1, 6, "Bank and receivables testing"),
        ("nurul", e4, 4, "Review of audit working papers"),
    ]:
        ts = sheet(key, -1, "submitted")
        for work_date, h in _spread(hours, week(-1)):
            db.session.add(TimesheetEntry(timesheet_id=ts.id, engagement_id=eng.id, work_date=work_date,
                                          hours=h, description=desc))

    # ------------------------------------------------------------- tax rules
    rules = {
        "COMMENCEMENT_NOTICE": TaxRule(
            code="COMMENCEMENT_NOTICE", name="Notify commencement of operations",
            base_date_type="commencement_date", offset_months=3, offset_days=0,
            description="Prototype assumption: notify within 3 months of commencement."),
        "CP204_NEW_COMPANY": TaxRule(
            code="CP204_NEW_COMPANY", name="First CP204 estimate (new company)",
            base_date_type="commencement_date", offset_months=3, offset_days=0,
            description="Prototype assumption: first estimate within 3 months of commencement."),
        "CP204_ANNUAL": TaxRule(
            code="CP204_ANNUAL", name="CP204 annual tax estimate",
            base_date_type="basis_period_start", offset_months=0, offset_days=-30,
            description="Prototype assumption: 30 days before the basis period starts."),
        "CP204A_REVISION_6": TaxRule(
            code="CP204A_REVISION_6", name="CP204A revision (6th month)",
            base_date_type="basis_period_start", offset_months=6, offset_days=-1,
            description="Prototype assumption: by the end of the 6th month of the basis period."),
    }
    db.session.add_all(rules.values())
    db.session.flush()

    # --------------------------------------------------------- tax deadlines
    db.session.add_all([
        TaxDeadline(client_id=sinar.id, engagement_id=e3.id, rule_id=rules["CP204_ANNUAL"].id,
                    title=f"CP204 annual tax estimate YA{T.year + 1}", due_date=T - timedelta(days=10),
                    responsible_user_id=u["ahmad"].id, status="pending"),
        TaxDeadline(client_id=kenanga.id, engagement_id=e2.id, rule_id=rules["CP204A_REVISION_6"].id,
                    title=f"CP204A revision (6th month) YA{T.year}", due_date=T + timedelta(days=14),
                    responsible_user_id=u["wong"].id, status="pending"),
        TaxDeadline(client_id=sinar.id, rule_id=rules["COMMENCEMENT_NOTICE"].id,
                    title="Notify commencement of operations", due_date=datetime(2019, 6, 1).date(),
                    responsible_user_id=u["rajesh"].id, status="completed",
                    completed_at=_at(datetime(2019, 5, 20).date()), completed_by_id=u["rajesh"].id,
                    evidence_note="Acknowledgement ref SIM-0001 (synthetic)"),
    ])

    db.session.commit()


def rebuild(app):
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_all()


if __name__ == "__main__":
    application = create_app()
    rebuild(application)
    with application.app_context():
        print(f"Seeded {application.config['SQLALCHEMY_DATABASE_URI']} (today = {today()}):")
        for model in [User, Client, Engagement, EngagementStaff, Allocation, Timesheet,
                      TimesheetEntry, TaxRule, TaxDeadline]:
            print(f"  {model.__tablename__:<18} {db.session.query(model).count()}")
