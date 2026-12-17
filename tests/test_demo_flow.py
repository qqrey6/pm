"""End-to-end check of the mandatory demonstration (PLAN 13). Owner: A.

Runs the Meranti flow through the real HTTP routes, the same way the demo
does it on screen. If this passes, the recorded demo will work.
"""
from datetime import date

from app.models import db, Client, Engagement, EngagementStaff, TaxDeadline, Timesheet, User
from app.services import dashboard, engagements, planner, timesheets
from tests.conftest import login

WEEK = "2026-12-14"  # Monday of DEMO_TODAY (2026-12-16)


def _uid(name):
    return User.query.filter_by(name=name).one().id


def test_meranti_demo_flow(client):
    nurul, lee = _uid("Nurul Aisyah binti Rahman"), _uid("Lee Mei Ling")
    login(client, "Nurul Aisyah binti Rahman")

    # 1. Create a lead
    client.post("/clients/leads/new", data={
        "company_name": "Meranti Components Sdn. Bhd.", "registration_no": "202601012345",
        "industry": "Manufacturing", "contact_name": "Siti Rahmah",
        "contact_email": "siti@meranti-components.example", "contact_phone": "012-345 6789",
        "commencement_date": "2026-10-01", "fye_month": "12", "lead_source": "referral"})
    m = Client.query.filter_by(company_name="Meranti Components Sdn. Bhd.").one()
    assert m.stage == "lead"

    # 2. Convert (same row, new client code)
    client.post(f"/clients/{m.id}/status", data={"lead_status": "qualified"})
    client.post(f"/clients/{m.id}/convert")
    assert m.stage == "client" and m.client_code == "C0003"
    assert Client.query.filter_by(company_name="Meranti Components Sdn. Bhd.").count() == 1

    # 3 + 4. Engagement with manager and staff
    client.post("/engagements/new", data={
        "client_id": m.id, "type": "audit", "title": "FY2026 Statutory Audit",
        "financial_year": "2026", "manager_id": nurul, "start_date": "2026-12-16",
        "deadline": "2027-03-31", "budgeted_hours": "5", "status": "in_progress",
        "staff_ids": str(lee)})
    e = Engagement.query.filter_by(client_id=m.id).one()
    assert e.manager_id == nurul
    assert EngagementStaff.query.filter_by(engagement_id=e.id, user_id=lee).count() == 1

    # 5. Tax deadline from a rule
    client.post("/tax/new", data={
        "client_id": m.id, "year": "2026", "rule_id": "1", "title": "Commencement notification",
        "due_date": "2027-01-01", "responsible_user_id": lee, "engagement_id": e.id, "save": "1"})
    assert TaxDeadline.query.filter_by(client_id=m.id).count() == 1

    # 6 + 7. Allocate 10h to Lee -> 46/40 over-allocated
    r = client.post("/planner/allocate", data={
        "user_id": lee, "engagement_id": e.id, "week_start": WEEK, "hours": "10"},
        follow_redirects=True)
    assert b"Over-allocation" in r.data
    assert planner.is_over_allocated(lee, date.fromisoformat(WEEK))

    # 8. Lee logs 8h and submits; Nurul approves
    login(client, "Lee Mei Ling")
    client.post(f"/timesheets/week?week={WEEK}", data={
        "week_start": WEEK, "engagement_id": e.id, "work_date": "2026-12-15",
        "hours": "8", "description": "Planning"})
    db.session.rollback()  # see rows committed by the request
    ts = Timesheet.query.filter_by(user_id=lee, week_start=date.fromisoformat(WEEK)).one()
    client.post(f"/timesheets/{ts.id}/submit")
    db.session.refresh(ts)
    assert ts.status == "submitted"
    login(client, "Nurul Aisyah binti Rahman")
    client.post(f"/timesheets/{ts.id}/approve", data={"review_comment": "OK"})
    db.session.refresh(ts)
    assert ts.status == "approved"

    # 9. Over budget: 8h actual vs 5h budget
    assert timesheets.actual_hours(e.id) == 8.0
    assert timesheets.variance_hours(e.id) == 3.0
    assert engagements.is_over_budget(e)

    # 10. Dashboard shows it all
    data = dashboard.get_dashboard_data()
    assert e in data["over_budget"]
    assert any(o["user"].id == lee for o in data["over_allocations"])
    assert client.get("/").status_code == 200


def test_self_approval_blocked_even_by_direct_post(client):
    login(client, "Nurul Aisyah binti Rahman")
    own = Timesheet.query.filter_by(user_id=_uid("Nurul Aisyah binti Rahman"),
                                    status="submitted").one()
    r = client.post(f"/timesheets/{own.id}/approve", follow_redirects=True)
    assert b"cannot approve your own" in r.data
    assert own.status == "submitted"


def test_assign_and_unassign_staff_persist(app):
    e = Engagement.query.filter_by(code="E0003").one()
    wong = _uid("Wong Jia Hui")
    engagements.assign_staff(e.id, wong)
    engagements.assign_staff(e.id, wong)  # idempotent
    assert EngagementStaff.query.filter_by(engagement_id=e.id, user_id=wong).count() == 1
    engagements.unassign_staff(e.id, wong)
    assert EngagementStaff.query.filter_by(engagement_id=e.id, user_id=wong).count() == 0
