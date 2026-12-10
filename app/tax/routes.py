"""Tax-deadline register (TX-01 to TX-05). Owner: C.

PLACEHOLDER from A's skeleton. C replaces this file; keep the blueprint name and
the endpoint names below, other pages already link to them (PLAN.md section 9).
"""
from flask import Blueprint, render_template

bp = Blueprint("tax", __name__)


@bp.route("/")
def index():
    return render_template("_coming_soon.html", module="Tax deadlines", owner="C")


@bp.route("/new", methods=["GET", "POST"])
def new():
    # Called as /tax/new?client_id=<id> from the client page.
    return render_template("_coming_soon.html", module="New tax deadline", owner="C")


@bp.route("/<int:deadline_id>")
def detail(deadline_id):
    return render_template("_coming_soon.html", module=f"Tax deadline #{deadline_id}", owner="C")
