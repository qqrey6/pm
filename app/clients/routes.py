"""Client & lead module (CL-01 to CL-05). Owner: A."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app import constants
from app.models import Client, db
from app.services import clients as svc
from app.services.common import current_user, parse_date

bp = Blueprint("clients", __name__)

FIELDS = [
    "company_name", "registration_no", "tax_file_no", "industry", "contact_name",
    "contact_email", "contact_phone", "address", "lead_source", "notes",
]


def _get_or_404(client_id):
    record = db.session.get(Client, client_id)
    if record is None:
        abort(404)
    return record


def _read_form(form):
    """Clean form values and a list of validation errors."""
    data = {f: (form.get(f) or "").strip() or None for f in FIELDS}
    errors = []
    if not data["company_name"]:
        errors.append("Company name is required.")
    if data["contact_email"] and "@" not in data["contact_email"]:
        errors.append("Contact email is not valid.")
    if data["lead_source"] and data["lead_source"] not in constants.LEAD_SOURCES:
        errors.append("Unknown lead source.")
    try:
        data["commencement_date"] = parse_date(form.get("commencement_date"))
    except ValueError:
        errors.append("Commencement date must be YYYY-MM-DD.")
    fye = (form.get("fye_month") or "").strip()
    data["fye_month"] = int(fye) if fye.isdigit() else None
    if data["fye_month"] is not None and not 1 <= data["fye_month"] <= 12:
        errors.append("FYE month must be between 1 and 12.")
    return data, errors


@bp.route("/")
def index():
    stage = request.args.get("stage") or None
    status = request.args.get("status") or None
    query = Client.query
    if stage in constants.CLIENT_STAGES:
        query = query.filter_by(stage=stage)
    if status in constants.LEAD_STATUSES:
        query = query.filter_by(lead_status=status)
    records = query.order_by(Client.stage.desc(), Client.company_name).all()
    return render_template("clients/index.html", records=records, stage=stage, status=status)


@bp.route("/leads/new", methods=["GET", "POST"])
def new_lead():
    data, duplicates = {}, []
    if request.method == "POST":
        data, errors = _read_form(request.form)
        for e in errors:
            flash(e, "danger")
        if not errors:
            duplicates = svc.find_possible_duplicates(
                data["company_name"], data["registration_no"], data["contact_email"])
            if duplicates and not request.form.get("confirm_not_duplicate"):
                flash("Possible duplicate found. Check the records below before saving.", "warning")
            else:
                lead = Client(stage="lead", lead_status="new", created_by_id=current_user().id, **data)
                db.session.add(lead)
                db.session.commit()
                flash(f"Lead created: {lead.company_name}.", "success")
                return redirect(url_for("clients.detail", client_id=lead.id))
    return render_template("clients/form.html", data=data, duplicates=duplicates, record=None)


@bp.route("/<int:client_id>")
def detail(client_id):
    record = _get_or_404(client_id)
    duplicates = []
    if record.stage == "lead":
        duplicates = svc.find_possible_duplicates(
            record.company_name, record.registration_no, record.contact_email, exclude_id=record.id)
    return render_template("clients/detail.html", record=record, duplicates=duplicates)


@bp.route("/<int:client_id>/edit", methods=["GET", "POST"])
def edit(client_id):
    record = _get_or_404(client_id)
    data, duplicates = {f: getattr(record, f) for f in FIELDS + ["commencement_date", "fye_month"]}, []
    if request.method == "POST":
        data, errors = _read_form(request.form)
        for e in errors:
            flash(e, "danger")
        if not errors:
            duplicates = svc.find_possible_duplicates(
                data["company_name"], data["registration_no"], data["contact_email"],
                exclude_id=record.id)
            if duplicates and not request.form.get("confirm_not_duplicate"):
                flash("Possible duplicate found. Check the records below before saving.", "warning")
            else:
                for key, value in data.items():
                    setattr(record, key, value)
                db.session.commit()
                flash("Details saved. Every module now shows the updated details.", "success")
                return redirect(url_for("clients.detail", client_id=record.id))
    return render_template("clients/form.html", data=data, duplicates=duplicates, record=record)


@bp.route("/<int:client_id>/status", methods=["POST"])
def update_status(client_id):
    record = _get_or_404(client_id)
    new_status = request.form.get("lead_status")
    if record.stage != "lead":
        flash("Only leads have a lead status.", "danger")
    elif new_status == "converted":
        flash("Use 'Convert to client' to convert a lead.", "warning")
    elif new_status not in constants.LEAD_STATUSES:
        flash("Unknown status.", "danger")
    else:
        record.lead_status = new_status
        db.session.commit()
        flash(f"{record.company_name}: status changed to {new_status}.", "success")
    return redirect(request.referrer or url_for("clients.detail", client_id=record.id))


@bp.route("/<int:client_id>/convert", methods=["POST"])
def convert(client_id):
    record = _get_or_404(client_id)
    if record.stage == "lead":
        duplicates = svc.find_possible_duplicates(
            record.company_name, record.registration_no, record.contact_email, exclude_id=record.id)
        if any(d.stage == "client" for d in duplicates) and not request.form.get("confirm_not_duplicate"):
            flash("This lead looks like an existing client. Tick the confirmation box to convert anyway.", "warning")
            return redirect(url_for("clients.detail", client_id=record.id))
    try:
        svc.convert_lead_to_client(record.id, current_user().id)
    except ValueError as exc:
        flash(str(exc), "danger")
    else:
        flash(f"Converted to client {record.client_code}. Its details are reused by every module.", "success")
    return redirect(url_for("clients.detail", client_id=record.id))
