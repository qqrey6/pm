"""Client & lead services (PLAN.md 8.2). Owner: A.

Leads and clients live in one table. Converting a lead changes the same row,
so client data is entered once and every module refers to it by client_id.
"""
import re
from datetime import datetime
from difflib import SequenceMatcher

from app.models import Client, db

# Company-type words ignored when comparing names. Order matters: longer first.
_SUFFIXES = ["sendirian berhad", "sdn bhd", "berhad", "bhd", "plt", "enterprise", "sdn"]
SIMILARITY_THRESHOLD = 0.85


def normalize_company_name(name: str) -> str:
    """'Sinar Harapan Trading Sdn. Bhd.' -> 'sinar harapan trading'."""
    text = re.sub(r"[^a-z0-9]+", " ", (name or "").lower())
    text = " " + " ".join(text.split()) + " "
    for suffix in _SUFFIXES:
        text = text.replace(f" {suffix} ", " ")
    return " ".join(text.split())


def _same(a, b):
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    return bool(a) and a == b


def find_possible_duplicates(company_name, registration_no=None, contact_email=None,
                             exclude_id=None) -> list:
    """Leads and clients that may be the same company.

    A record matches if any of these hold:
      (a) the normalised names are equal
      (b) the normalised names are at least 85% similar (difflib)
      (c) the same non-empty registration_no
      (d) the same non-empty contact_email (case-insensitive)
    Each returned Client gets a `duplicate_reasons` list for display.
    """
    target = normalize_company_name(company_name)
    matches = []
    for c in Client.query.order_by(Client.id).all():
        if exclude_id is not None and c.id == exclude_id:
            continue
        reasons = []
        other = normalize_company_name(c.company_name)
        if target and other == target:
            reasons.append("same company name")
        elif target and other and SequenceMatcher(None, target, other).ratio() >= SIMILARITY_THRESHOLD:
            reasons.append("similar company name")
        if _same(registration_no, c.registration_no):
            reasons.append("same registration no.")
        if _same(contact_email, c.contact_email):
            reasons.append("same contact email")
        if reasons:
            c.duplicate_reasons = reasons
            matches.append(c)
    return matches


def next_client_code() -> str:
    codes = [c for (c,) in db.session.query(Client.client_code).filter(Client.client_code.isnot(None))]
    numbers = [int(c[1:]) for c in codes if c[1:].isdigit()]
    return f"C{(max(numbers) if numbers else 0) + 1:04d}"


def convert_lead_to_client(client_id, user_id) -> Client:
    """Turn a lead into a client in place. Raises ValueError if not allowed."""
    record = db.session.get(Client, client_id)
    if record is None:
        raise ValueError("Lead not found.")
    if record.stage != "lead":
        raise ValueError(f"{record.company_name} is already a client.")
    if record.lead_status == "lost":
        raise ValueError("A lost lead cannot be converted. Change its status first.")
    record.stage = "client"
    record.lead_status = "converted"
    record.client_code = next_client_code()
    record.converted_at = datetime.now()
    record.converted_by_id = user_id
    db.session.commit()
    return record


def list_clients(stage=None) -> list:
    """All records, or only one stage. Other modules' dropdowns use list_clients(stage="client")."""
    query = Client.query
    if stage:
        query = query.filter_by(stage=stage)
    return query.order_by(Client.company_name).all()
