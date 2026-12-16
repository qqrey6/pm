"""Tests for the tax-deadline register (owner: C).

Run:  pytest tests/test_tax.py -v

Covers PLAN §17: T08 (TX-03), T09 (TX-04), T10 (TX-05), plus TX-01/TX-02.
Uses create_app(test_config) from A's skeleton (DEMO_TODAY is an ISO string).
"""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app import create_app
from app.constants import UNVERIFIED_LABEL
from app.models import db, Client, TaxDeadline, TaxRule, User
from app.services import tax

TODAY_STR = "2026-12-17"
TODAY = date.fromisoformat(TODAY_STR)


# ---------------------------------------------------------------------------
# Pure date rules (no database)
# ---------------------------------------------------------------------------
def test_basis_period_start_december_fye():
    c = SimpleNamespace(fye_month=12)
    assert tax.basis_period_start(c, 2027) == date(2027, 1, 1)


def test_basis_period_start_june_fye():
    c = SimpleNamespace(fye_month=6)
    assert tax.basis_period_start(c, 2027) == date(2026, 7, 1)


def test_add_months_clamps_month_end():
    assert tax.add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert tax.add_months(date(2026, 3, 15), -3) == date(2025, 12, 15)


def test_calculate_due_date_commencement_rule():        # TX-01: Meranti demo case
    rule = SimpleNamespace(base_date_type="commencement_date", offset_months=3, offset_days=0)
    meranti = SimpleNamespace(commencement_date=date(2026, 10, 1), fye_month=12)
    assert tax.calculate_due_date(rule, meranti, 2027) == date(2027, 1, 1)


def test_calculate_due_date_basis_period_rule():
    rule = SimpleNamespace(base_date_type="basis_period_start", offset_months=0, offset_days=-30)
    c = SimpleNamespace(commencement_date=None, fye_month=12)
    assert tax.calculate_due_date(rule, c, 2027) == date(2026, 12, 2)


def test_calculate_due_date_missing_base_returns_none():
    rule = SimpleNamespace(base_date_type="commencement_date", offset_months=3, offset_days=0)
    c = SimpleNamespace(commencement_date=None, fye_month=None)
    assert tax.calculate_due_date(rule, c, 2027) is None


# ---------------------------------------------------------------------------
# Database + pages
# ---------------------------------------------------------------------------
@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "DEMO_TODAY": TODAY.isoformat(), "WTF_CSRF_ENABLED": False})
    with app.app_context():
        db.create_all()
        nurul = User(id=2, name="Nurul Aisyah binti Rahman", role="manager",
                     email="nurul@auditflow.example")
        lee = User(id=4, name="Lee Mei Ling", role="staff", email="lee@auditflow.example")
        wong = User(id=6, name="Wong Jia Hui", role="staff", email="wong@auditflow.example")
        meranti = Client(id=3, stage="client", lead_status="converted", client_code="C0003",
                         company_name="Meranti Components Sdn. Bhd.",
                         commencement_date=date(2026, 10, 1), fye_month=12)
        lead = Client(id=9, stage="lead", lead_status="new",
                      company_name="Pelangi Foods Sdn. Bhd.")
        rule = TaxRule(id=1, code="CP204_NEW_COMPANY", name="First CP204 estimate (new company)",
                       base_date_type="commencement_date", offset_months=3, offset_days=0)
        db.session.add_all([nurul, lee, wong, meranti, lead, rule])
        db.session.add_all([
            TaxDeadline(id=1, client_id=3, title="Overdue one", due_date=TODAY - timedelta(days=10),
                        responsible_user_id=4, status="pending"),
            TaxDeadline(id=2, client_id=3, title="Upcoming one", due_date=TODAY + timedelta(days=14),
                        responsible_user_id=4, status="pending"),
            TaxDeadline(id=3, client_id=3, title="Far away", due_date=TODAY + timedelta(days=90),
                        responsible_user_id=4, status="pending"),
        ])
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


def login(client, user_id):
    with client.session_transaction() as s:
        s["user_id"] = user_id


def test_T08_upcoming_and_overdue_lists(app):                       # TX-03
    with app.app_context():
        assert [d.id for d in tax.list_overdue()] == [1]
        assert [d.id for d in tax.list_upcoming()] == [2]
        assert 3 not in [d.id for d in tax.list_upcoming()]
        page = app.test_client()
        login(page, 4)
        html = page.get("/tax/?filter=overdue").get_data(as_text=True)
        assert "Overdue one" in html and "Upcoming one" not in html


def test_T09_complete_without_evidence_is_rejected(app):            # TX-04
    with app.app_context():
        with pytest.raises(ValueError):
            tax.mark_completed(2, 4, "   ")
        page = app.test_client()
        login(page, 4)
        r = page.post("/tax/2/complete", data={"evidence_note": ""}, follow_redirects=True)
        assert "evidence is required" in r.get_data(as_text=True)
        assert db.session.get(TaxDeadline, 2).status == "pending"


def test_complete_with_evidence_records_it(app):                     # TX-04 positive
    with app.app_context():
        page = app.test_client()
        login(page, 4)
        page.post("/tax/2/complete", data={"evidence_note": "Ack ref SIM-0002 (synthetic)"})
        d = db.session.get(TaxDeadline, 2)
        assert d.status == "completed" and d.completed_by_id == 4
        assert d.evidence_note == "Ack ref SIM-0002 (synthetic)"
        assert 2 not in [x.id for x in tax.list_upcoming()]


def test_other_staff_cannot_complete_even_by_direct_post(app):       # TX-02 / NF-02
    with app.app_context():
        page = app.test_client()
        login(page, 6)                     # Wong is not responsible and not a manager
        page.post("/tax/2/complete", data={"evidence_note": "x"})
        assert db.session.get(TaxDeadline, 2).status == "pending"


def test_T10_rule_offset_change_changes_due_date_and_label_shown(app):  # TX-05
    with app.app_context():
        meranti = db.session.get(Client, 3)
        rule = db.session.get(TaxRule, 1)
        assert tax.calculate_due_date(rule, meranti, 2027) == date(2027, 1, 1)
        page = app.test_client()
        login(page, 2)
        page.post("/tax/rules/1/edit", data={"offset_months": "4", "offset_days": "0",
                                             "is_active": "on", "name": rule.name})
        db.session.refresh(rule)
        assert tax.calculate_due_date(rule, meranti, 2027) == date(2027, 2, 1)
        assert UNVERIFIED_LABEL in page.get("/tax/rules").get_data(as_text=True)


def test_staff_cannot_edit_rules(app):                                # NF-02
    with app.app_context():
        page = app.test_client()
        login(page, 4)
        page.post("/tax/rules/1/edit", data={"offset_months": "9", "offset_days": "0"})
        assert db.session.get(TaxRule, 1).offset_months == 3


def test_add_deadline_for_meranti_via_page(app):                      # TX-01, TX-02, CL-04
    with app.app_context():
        page = app.test_client()
        login(page, 2)
        # Calculate button pre-fills the date from the rule
        html = page.get("/tax/new?client_id=3&rule_id=1&calculate=1").get_data(as_text=True)
        assert 'value="2027-01-01"' in html
        assert "Meranti Components Sdn. Bhd." in html
        assert 'name="company_name"' not in html          # no client text box (single-source)
        page.post("/tax/new", data={"save": "1", "client_id": "3", "rule_id": "1",
                                    "year": "2027", "title": "First CP204 – Meranti",
                                    "due_date": "2027-01-01", "responsible_user_id": "4"})
        d = TaxDeadline.query.filter_by(title="First CP204 – Meranti").one()
        assert d.responsible_user_id == 4 and d.due_date == date(2027, 1, 1)
        assert d in tax.list_upcoming()                   # 15 days after TODAY


def test_lead_cannot_get_a_tax_deadline(app):
    with app.app_context():
        with pytest.raises(ValueError):
            tax.create_deadline(9, "x", TODAY, 4)
