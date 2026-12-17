"""Acceptance tests T01-T28, one per row of the report's test table (Section 8).

Each test name starts with its test ID and requirement ID, so the pytest
output is the evidence for the "Actual" and "Pass/Fail" columns.
Run: python -m pytest tests/test_acceptance.py -v
"""
from datetime import date

from app.models import (Allocation, Availability, Client, Engagement, EngagementStaff,
                        TaxDeadline, TaxRule, Timesheet, User, db)
from app.services import engagements, planner, tax, timesheets
from tests.conftest import login

TODAY = date(2026, 12, 16)          # DEMO_TODAY in conftest
WEEK = date(2026, 12, 14)           # Monday of TODAY

MERANTI = {
    "company_name": "Meranti Components Sdn. Bhd.", "registration_no": "202601012345",
    "tax_file_no": "C 2345678901", "industry": "Manufacturing", "contact_name": "Siti Rahmah",
    "contact_email": "siti@meranti-components.example", "contact_phone": "012-345 6789",
    "commencement_date": "2026-10-01", "fye_month": "12", "lead_source": "referral",
}


def uid(name):
    return User.query.filter_by(name=name).one().id


def fresh():
    """Drop cached objects so we read what the request committed."""
    db.session.expire_all()


def make_meranti_client(client):
    client.post("/clients/leads/new", data=MERANTI)
    m = Client.query.filter_by(company_name=MERANTI["company_name"]).one()
    client.post(f"/clients/{m.id}/status", data={"lead_status": "qualified"})
    client.post(f"/clients/{m.id}/convert")
    fresh()
    return m


def new_engagement(client, client_id, **over):
    data = {"client_id": client_id, "type": "audit", "title": "FY2026 Statutory Audit",
            "financial_year": "2026", "manager_id": uid("Nurul Aisyah binti Rahman"),
            "start_date": "2026-12-16", "deadline": "2027-03-31", "budgeted_hours": "5",
            "status": "in_progress"}
    data.update(over)
    return client.post("/engagements/new", data=data, follow_redirects=True)


# --- Client and lead management -------------------------------------------

def test_T01_CL01_create_lead(as_nurul):
    as_nurul.post("/clients/leads/new", data=MERANTI)
    m = Client.query.filter_by(company_name=MERANTI["company_name"]).one()
    assert m.stage == "lead" and m.lead_status == "new"
    assert m.registration_no == "202601012345" and m.tax_file_no == "C 2345678901"
    assert m.contact_email == MERANTI["contact_email"] and m.fye_month == 12
    assert m.commencement_date == date(2026, 10, 1) and m.lead_source == "referral"


def test_T02_CL02_update_lead_status(as_nurul):
    lead = Client.query.filter_by(stage="lead", lead_status="new").first()
    for s in ("contacted", "qualified"):
        as_nurul.post(f"/clients/{lead.id}/status", data={"lead_status": s})
        fresh()
        assert db.session.get(Client, lead.id).lead_status == s
    other = Client.query.filter_by(stage="lead", lead_status="contacted").first()
    as_nurul.post(f"/clients/{other.id}/status", data={"lead_status": "lost"})
    fresh()
    assert db.session.get(Client, other.id).lead_status == "lost"


def test_T03_CL03_convert_in_place(as_nurul):
    before = Client.query.count()
    m = make_meranti_client(as_nurul)
    m = db.session.get(Client, m.id)
    assert Client.query.count() == before + 1          # only the lead row, no copy
    assert m.stage == "client" and m.lead_status == "converted"
    assert m.client_code == "C0003"
    assert m.converted_at is not None and m.converted_by_id == uid("Nurul Aisyah binti Rahman")


def test_T04_CL04_reuse_without_reentry(as_nurul):
    for url in ("/engagements/new", "/tax/new"):
        html = as_nurul.get(url).get_data(as_text=True)
        assert 'name="client_id"' in html and "<select" in html
        for field in ("company_name", "contact_name", "contact_email", "registration_no"):
            assert f'name="{field}"' not in html


def test_T05_CL05_duplicate_detection(as_nurul):
    r = as_nurul.post("/clients/leads/new", data={"company_name": "Sinar Harapan Trading Sdn Bhd"},
                      follow_redirects=True)
    assert b"Sinar Harapan Trading Sdn. Bhd." in r.data           # warning lists the match
    assert Client.query.filter(Client.company_name == "Sinar Harapan Trading Sdn Bhd").count() == 0
    as_nurul.post("/clients/leads/new", data={"company_name": "Sinar Harapan Trading Sdn Bhd",
                                              "confirm_not_duplicate": "1"})
    assert Client.query.filter(Client.company_name == "Sinar Harapan Trading Sdn Bhd").count() == 1


# --- Engagement management ------------------------------------------------

def test_T06_EN01_create_engagement(as_nurul):
    m = make_meranti_client(as_nurul)
    new_engagement(as_nurul, m.id)
    e = Engagement.query.filter_by(client_id=m.id).one()
    assert e.code == "E0005" and e.type == "audit"
    assert e.title == "FY2026 Statutory Audit" and e.financial_year == 2026


def test_T07_EN02_assign_manager_and_staff(as_nurul):
    m = make_meranti_client(as_nurul)
    nurul, lee, wong = uid("Nurul Aisyah binti Rahman"), uid("Lee Mei Ling"), uid("Wong Jia Hui")
    new_engagement(as_nurul, m.id, staff_ids=[str(lee), str(nurul)])
    e = Engagement.query.filter_by(client_id=m.id).one()
    assert e.manager_id == nurul
    staff = {s.user_id for s in EngagementStaff.query.filter_by(engagement_id=e.id)}
    assert staff == {lee}                                  # manager not duplicated as staff
    as_nurul.post(f"/engagements/{e.id}/staff", data={"user_id": wong})
    as_nurul.post(f"/engagements/{e.id}/staff/{lee}/remove")
    staff = {s.user_id for s in EngagementStaff.query.filter_by(engagement_id=e.id)}
    assert staff == {wong}


def test_T08_EN03_validation_and_status(as_nurul):
    m = make_meranti_client(as_nurul)
    r = new_engagement(as_nurul, m.id, start_date="2026-12-16", deadline="2026-12-01")
    assert b"Deadline must be on or after start date" in r.data
    r = new_engagement(as_nurul, m.id, budgeted_hours="0")
    assert b"Budgeted hours must be greater than 0" in r.data
    assert Engagement.query.filter_by(client_id=m.id).count() == 0
    new_engagement(as_nurul, m.id, status="planned")
    e = Engagement.query.filter_by(client_id=m.id).one()
    for s in ("in_progress", "under_review", "completed"):
        as_nurul.post(f"/engagements/{e.id}/edit", data={
            "client_id": m.id, "type": "audit", "title": e.title, "financial_year": "2026",
            "manager_id": e.manager_id, "start_date": "2026-12-16", "deadline": "2027-03-31",
            "budgeted_hours": "5", "status": s})
        fresh()
        assert db.session.get(Engagement, e.id).status == s


def test_T09_EN04_overdue(as_nurul):
    e2 = Engagement.query.filter_by(code="E0002").one()
    assert engagements.is_overdue(e2)
    html = as_nurul.get("/engagements/?flag=overdue").get_data(as_text=True)
    assert "E0002" in html and "Overdue" in html
    assert "E0001" not in html


def test_T10_EN05_over_budget(as_nurul):
    e1 = Engagement.query.filter_by(code="E0001").one()
    assert timesheets.actual_hours(e1.id) == 112.0
    assert timesheets.variance_hours(e1.id) == 12.0
    html = as_nurul.get("/engagements/?flag=over_budget").get_data(as_text=True)
    assert "E0001" in html and "E0002" not in html
    detail = as_nurul.get(f"/engagements/{e1.id}").get_data(as_text=True)
    assert "+12.0h" in detail and "Over budget" in detail


# --- Tax-deadline register ------------------------------------------------

def test_T11_TX01_manual_and_rule_deadlines(as_nurul):
    m = make_meranti_client(as_nurul)
    lee = uid("Lee Mei Ling")
    as_nurul.post("/tax/new", data={"client_id": m.id, "title": "Manual milestone",
                                    "due_date": "2027-02-15", "responsible_user_id": lee,
                                    "save": "1"})
    rule = TaxRule.query.filter_by(code="CP204_NEW_COMPANY").one()
    expected = tax.calculate_due_date(rule, db.session.get(Client, m.id), 2026)
    assert expected is not None
    r = as_nurul.post("/tax/new", data={"client_id": m.id, "rule_id": rule.id, "year": "2026",
                                        "calculate": "1"})
    assert expected.isoformat().encode() in r.data           # form pre-filled from the rule
    as_nurul.post("/tax/new", data={"client_id": m.id, "rule_id": rule.id, "year": "2026",
                                    "title": "CP204 new company", "due_date": expected.isoformat(),
                                    "responsible_user_id": lee, "save": "1"})
    dues = {d.title: d.due_date for d in TaxDeadline.query.filter_by(client_id=m.id)}
    assert dues == {"Manual milestone": date(2027, 2, 15), "CP204 new company": expected}


def test_T12_TX02_responsible_employee(as_nurul):
    m = make_meranti_client(as_nurul)
    wong = uid("Wong Jia Hui")
    as_nurul.post("/tax/new", data={"client_id": m.id, "title": "Milestone",
                                    "due_date": "2027-02-15", "responsible_user_id": wong,
                                    "save": "1"})
    d = TaxDeadline.query.filter_by(client_id=m.id).one()
    assert d.responsible_user_id == wong
    assert b"Wong Jia Hui" in as_nurul.get(f"/tax/{d.id}").data


def test_T13_TX03_upcoming_and_overdue(as_nurul):
    overdue = [d.title for d in tax.list_overdue()]
    upcoming = [d.title for d in tax.list_upcoming()]
    assert len(overdue) == 1 and "CP204 annual" in overdue[0]
    assert len(upcoming) == 1 and "CP204A" in upcoming[0]
    html = as_nurul.get("/tax/").get_data(as_text=True)
    assert "Overdue" in html and "Upcoming" in html


def test_T14_TX04_evidence_required(client):
    login(client, "Ahmad Faiz bin Ismail")                   # responsible for deadline 1
    d = TaxDeadline.query.filter_by(status="pending").order_by(TaxDeadline.due_date).first()
    r = client.post(f"/tax/{d.id}/complete", data={"evidence_note": "  "}, follow_redirects=True)
    assert b"evidence is required" in r.data
    fresh()
    assert db.session.get(TaxDeadline, d.id).status == "pending"
    client.post(f"/tax/{d.id}/complete", data={"evidence_note": "SIM-9999 (synthetic)"})
    fresh()
    d = db.session.get(TaxDeadline, d.id)
    assert d.status == "completed" and d.evidence_note == "SIM-9999 (synthetic)"
    assert d.completed_by_id == uid("Ahmad Faiz bin Ismail") and d.completed_at is not None


def test_T15_TX05_configurable_unverified_rules(as_nurul):
    m = make_meranti_client(as_nurul)
    rule = TaxRule.query.filter_by(code="CP204_NEW_COMPANY").one()
    c = db.session.get(Client, m.id)
    before = tax.calculate_due_date(rule, c, 2026)
    as_nurul.post(f"/tax/rules/{rule.id}/edit", data={
        "offset_months": str(rule.offset_months + 1), "offset_days": str(rule.offset_days),
        "is_active": "on", "name": rule.name, "description": rule.description or ""})
    fresh()
    after = tax.calculate_due_date(db.session.get(TaxRule, rule.id), c, 2026)
    assert after != before and after > before
    assert b"Unverified prototype rule" in as_nurul.get("/tax/rules").data
    d = TaxDeadline.query.first()
    assert b"Unverified prototype rule" in as_nurul.get(f"/tax/{d.id}").data


# --- Staff planner --------------------------------------------------------

def test_T16_SP01_available_hours(as_nurul):
    wong = uid("Wong Jia Hui")
    assert planner.available_hours(wong, WEEK) == 40.0
    as_nurul.post("/planner/availability", data={"user_id": wong, "week_start": WEEK.isoformat(),
                                                 "available_hours": "24", "note": "Leave"})
    fresh()
    assert planner.available_hours(wong, WEEK) == 24.0
    assert Availability.query.filter_by(user_id=wong, week_start=WEEK).one().available_hours == 24.0


def test_T17_SP02_allocate_auto_assigns(as_nurul):
    lee = uid("Lee Mei Ling")
    e3 = Engagement.query.filter_by(code="E0003").one()
    assert EngagementStaff.query.filter_by(engagement_id=e3.id, user_id=lee).count() == 0
    as_nurul.post("/planner/allocate", data={"user_id": lee, "engagement_id": e3.id,
                                             "week_start": WEEK.isoformat(), "hours": "2"})
    assert Allocation.query.filter_by(user_id=lee, engagement_id=e3.id, week_start=WEEK).count() == 1
    assert EngagementStaff.query.filter_by(engagement_id=e3.id, user_id=lee).count() == 1


def test_T18_SP03_over_allocation_alert(as_nurul):
    lee = uid("Lee Mei Ling")
    assert planner.allocated_hours(lee, WEEK) == 36.0
    m = make_meranti_client(as_nurul)
    new_engagement(as_nurul, m.id)
    e = Engagement.query.filter_by(client_id=m.id).one()
    r = as_nurul.post("/planner/allocate", data={"user_id": lee, "engagement_id": e.id,
                                                 "week_start": WEEK.isoformat(), "hours": "10"},
                      follow_redirects=True)
    assert planner.allocated_hours(lee, WEEK) == 46.0          # saved, not blocked
    assert b"Over-allocation warning" in r.data and b"46.0h" in r.data
    assert b"table-danger" in r.data                           # red row highlight


# --- Timesheets and time costing ------------------------------------------

def test_T19_TS01_record_hours(client):
    lee = login(client, "Lee Mei Ling").id
    url = f"/timesheets/week?week={WEEK.isoformat()}"
    page = client.get(url).get_data(as_text=True)
    assert "E0001" in page and "E0002" not in page             # only assigned engagements
    e1 = Engagement.query.filter_by(code="E0001").one()
    for bad in ("0", "25"):
        r = client.post(url, data={"week_start": WEEK.isoformat(), "engagement_id": e1.id,
                                   "work_date": "2026-12-15", "hours": bad},
                        follow_redirects=True)
        assert b"Hours must be greater than 0 and at most 24" in r.data
    e2 = Engagement.query.filter_by(code="E0002").one()
    r = client.post(url, data={"week_start": WEEK.isoformat(), "engagement_id": e2.id,
                               "work_date": "2026-12-15", "hours": "2"}, follow_redirects=True)
    assert b"only log hours on engagements assigned to you" in r.data
    client.post(url, data={"week_start": WEEK.isoformat(), "engagement_id": e1.id,
                           "work_date": "2026-12-15", "hours": "8"})
    fresh()
    ts = Timesheet.query.filter_by(user_id=lee, week_start=WEEK).one()
    assert [en.hours for en in ts.entries] == [8.0]


def test_T20_TS02_submit(client):
    lee = login(client, "Lee Mei Ling").id
    url = f"/timesheets/week?week={WEEK.isoformat()}"
    client.get(url)
    ts = Timesheet.query.filter_by(user_id=lee, week_start=WEEK).one()
    r = client.post(f"/timesheets/{ts.id}/submit", follow_redirects=True)
    assert b"Cannot submit an empty timesheet" in r.data
    fresh()
    assert db.session.get(Timesheet, ts.id).status == "draft"
    e1 = Engagement.query.filter_by(code="E0001").one()
    client.post(url, data={"week_start": WEEK.isoformat(), "engagement_id": e1.id,
                           "work_date": "2026-12-15", "hours": "8"})
    client.post(f"/timesheets/{ts.id}/submit")
    fresh()
    ts = db.session.get(Timesheet, ts.id)
    assert ts.status == "submitted" and ts.submitted_at is not None


def test_T21_TS03_approve_and_reject(as_nurul):
    ahmad = Timesheet.query.filter_by(user_id=uid("Ahmad Faiz bin Ismail"), status="submitted").one()
    as_nurul.post(f"/timesheets/{ahmad.id}/approve", data={"review_comment": "Checked"})
    fresh()
    ts = db.session.get(Timesheet, ahmad.id)
    assert ts.status == "approved" and ts.reviewed_by_id == uid("Nurul Aisyah binti Rahman")
    assert ts.reviewed_at is not None and ts.review_comment == "Checked"
    login(as_nurul, "Rajesh a/l Kumar")
    own = Timesheet.query.filter_by(user_id=uid("Nurul Aisyah binti Rahman"), status="submitted").one()
    as_nurul.post(f"/timesheets/{own.id}/reject", data={"review_comment": "Split by task"})
    fresh()
    ts = db.session.get(Timesheet, own.id)
    assert ts.status == "rejected" and ts.review_comment == "Split by task"


def test_T22_TS04_self_approval_blocked(as_nurul):
    own = Timesheet.query.filter_by(user_id=uid("Nurul Aisyah binti Rahman"), status="submitted").one()
    page = as_nurul.get("/timesheets/review").get_data(as_text=True)
    assert "Self-approval prohibited" in page          # own row is labelled in the queue
    r = as_nurul.post(f"/timesheets/{own.id}/approve", follow_redirects=True)   # direct POST
    assert b"cannot approve your own timesheet" in r.data
    fresh()
    assert db.session.get(Timesheet, own.id).status == "submitted"


def test_T23_TS05_actual_hours_cost_variance(as_nurul):
    e1 = Engagement.query.filter_by(code="E0001").one()
    assert timesheets.actual_hours(e1.id) == 112.0             # approved only; 6h submitted excluded
    assert timesheets.actual_cost(e1.id) == 112.0 * 60.0
    ahmad = Timesheet.query.filter_by(user_id=uid("Ahmad Faiz bin Ismail"), status="submitted").one()
    as_nurul.post(f"/timesheets/{ahmad.id}/approve", data={"review_comment": "OK"})
    fresh()
    assert timesheets.actual_hours(e1.id) == 118.0
    assert timesheets.variance_hours(e1.id) == 18.0
    assert b"+18.0h" in as_nurul.get(f"/engagements/{e1.id}").data


# --- Dashboard ------------------------------------------------------------

def test_T24_DB01_engagements_by_status(as_nurul):
    assert engagements.count_by_status() == {"planned": 1, "in_progress": 2,
                                             "under_review": 1, "completed": 0}
    assert as_nurul.get("/").status_code == 200


def test_T25_DB02_deadlines(as_nurul):
    html = as_nurul.get("/").get_data(as_text=True)
    for d in tax.list_overdue() + tax.list_upcoming():
        assert d.title in html and f"/tax/{d.id}" in html


def test_T26_DB03_over_budget(as_nurul):
    html = as_nurul.get("/").get_data(as_text=True)
    e1 = Engagement.query.filter_by(code="E0001").one()
    assert "E0001" in html and f"/engagements/{e1.id}" in html


def test_T27_DB04_over_allocation(as_nurul):
    lee = uid("Lee Mei Ling")
    e1 = Engagement.query.filter_by(code="E0001").one()
    as_nurul.post("/planner/allocate", data={"user_id": lee, "engagement_id": e1.id,
                                             "week_start": WEEK.isoformat(), "hours": "46"})
    html = as_nurul.get("/").get_data(as_text=True)
    assert "Lee Mei Ling" in html and "46.0h" in html and "/planner/" in html


def test_T28_DB05_awaiting_review(as_nurul):
    html = as_nurul.get("/").get_data(as_text=True)
    assert "Ahmad Faiz bin Ismail" in html and "/timesheets/review" in html
    e4 = Engagement.query.filter_by(code="E0004").one()
    assert "E0004" in html and f"/engagements/{e4.id}" in html
