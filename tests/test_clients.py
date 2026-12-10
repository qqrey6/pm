"""Client & lead tests (CL-01 to CL-05, NF-02). Owner: A."""
from sqlalchemy import func

from app.models import Client, Engagement, Timesheet, TimesheetEntry, db
from app.services import clients as svc

MERANTI = {
    "company_name": "Meranti Components Sdn. Bhd.",
    "registration_no": "202601012345",
    "contact_name": "Siti Rahmah",
    "contact_email": "siti@meranti-components.example",
    "contact_phone": "012-345 6789",
    "industry": "Manufacturing",
    "commencement_date": "2026-10-01",
    "fye_month": "12",
    "lead_source": "referral",
}


def test_pages_need_a_user(client):
    resp = client.get("/clients/")
    assert resp.status_code == 302
    assert "/switch-user" in resp.headers["Location"]


def test_switch_user(client):
    nurul = Client.query.session.execute(db.text("SELECT id FROM users WHERE role='manager' LIMIT 1")).scalar()
    resp = client.post("/switch-user", data={"user_id": nurul}, follow_redirects=True)
    assert resp.status_code == 200
    assert b"You are now acting as" in resp.data


def test_every_nav_page_opens(as_nurul):
    for path in ["/", "/clients/", "/clients/leads/new", "/engagements/", "/tax/",
                 "/planner/", "/timesheets/", "/timesheets/review", "/clients/1"]:
        assert as_nurul.get(path).status_code == 200, path


def test_create_lead_cl01(as_nurul):
    resp = as_nurul.post("/clients/leads/new", data=MERANTI)
    assert resp.status_code == 302
    lead = Client.query.filter_by(registration_no="202601012345").one()
    assert lead.stage == "lead" and lead.lead_status == "new"
    assert lead.fye_month == 12 and lead.commencement_date.isoformat() == "2026-10-01"
    assert lead.created_by.name == "Nurul Aisyah binti Rahman"


def test_update_lead_status_cl02(as_nurul):
    lead = Client.query.filter_by(company_name="Bukit Jalil Engineering Sdn. Bhd.").one()
    as_nurul.post(f"/clients/{lead.id}/status", data={"lead_status": "qualified"})
    assert db.session.get(Client, lead.id).lead_status == "qualified"


def test_status_cannot_be_set_to_converted_directly(as_nurul):
    lead = Client.query.filter_by(company_name="Bukit Jalil Engineering Sdn. Bhd.").one()
    as_nurul.post(f"/clients/{lead.id}/status", data={"lead_status": "converted"})
    assert db.session.get(Client, lead.id).stage == "lead"


def test_convert_lead_cl03_reuses_same_row(as_nurul):
    as_nurul.post("/clients/leads/new", data=MERANTI)
    lead = Client.query.filter_by(registration_no="202601012345").one()
    before = Client.query.count()
    as_nurul.post(f"/clients/{lead.id}/convert")
    converted = db.session.get(Client, lead.id)
    assert converted.stage == "client"
    assert converted.lead_status == "converted"
    assert converted.client_code == "C0003"
    assert converted.converted_by.name == "Nurul Aisyah binti Rahman"
    assert Client.query.count() == before  # no copy made: single source (CL-04)
    assert converted in svc.list_clients(stage="client")


def test_lost_lead_cannot_be_converted(as_nurul):
    lead = Client.query.filter_by(company_name="Pelangi Foods Sdn. Bhd.").one()
    lead.lead_status = "lost"
    db.session.commit()
    resp = as_nurul.post(f"/clients/{lead.id}/convert", follow_redirects=True)
    assert b"cannot be converted" in resp.data
    assert db.session.get(Client, lead.id).stage == "lead"


def test_duplicate_name_blocks_save_until_confirmed_cl05(as_nurul):
    data = {"company_name": "Sinar Harapan Trading Sdn Bhd"}  # no full stops
    resp = as_nurul.post("/clients/leads/new", data=data)
    assert resp.status_code == 200 and b"Possible duplicate" in resp.data
    assert Client.query.filter_by(company_name="Sinar Harapan Trading Sdn Bhd").count() == 0

    resp = as_nurul.post("/clients/leads/new", data={**data, "confirm_not_duplicate": "1"})
    assert resp.status_code == 302
    assert Client.query.filter_by(company_name="Sinar Harapan Trading Sdn Bhd").count() == 1


def test_duplicate_rules(app):
    assert svc.normalize_company_name("Sinar Harapan Trading Sdn. Bhd.") == "sinar harapan trading"
    assert [c.client_code for c in svc.find_possible_duplicates("SINAR HARAPAN TRADING")] == ["C0001"]
    assert svc.find_possible_duplicates("Sinar Harapen Trading")  # typo, similar name
    assert svc.find_possible_duplicates("Totally Different Name", registration_no="201501000222")
    assert svc.find_possible_duplicates("X", contact_email="HAFIZ@sinarharapan.example")
    assert svc.find_possible_duplicates("Meranti Components Sdn. Bhd.") == []


def test_converting_a_lead_that_matches_a_client_needs_confirmation(as_nurul):
    as_nurul.post("/clients/leads/new", data={"company_name": "Kenanga Logistic", "confirm_not_duplicate": "1"})
    lead = Client.query.filter_by(company_name="Kenanga Logistic").one()
    as_nurul.post(f"/clients/{lead.id}/convert")
    assert db.session.get(Client, lead.id).stage == "lead"
    as_nurul.post(f"/clients/{lead.id}/convert", data={"confirm_not_duplicate": "1"})
    assert db.session.get(Client, lead.id).stage == "client"


def test_edit_updates_the_single_record(as_nurul):
    sinar = Client.query.filter_by(client_code="C0001").one()
    data = {"company_name": sinar.company_name, "contact_name": "New Contact",
            "registration_no": sinar.registration_no}
    as_nurul.post(f"/clients/{sinar.id}/edit", data=data)
    assert db.session.get(Client, sinar.id).contact_name == "New Contact"


def test_seed_matches_plan(app):
    def approved_hours(code):
        return db.session.query(func.sum(TimesheetEntry.hours)).join(Timesheet).join(Engagement).filter(
            Engagement.code == code, Timesheet.status == "approved").scalar() or 0

    assert approved_hours("E0001") == 112
    assert approved_hours("E0002") == 20
    assert approved_hours("E0004") == 70
    assert Timesheet.query.filter_by(status="submitted").count() == 2
    assert Client.query.filter(Client.company_name.like("Meranti%")).count() == 0
