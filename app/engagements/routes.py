"""Engagement module (EN-01 to EN-05). Owner: B.

PLACEHOLDER from A's skeleton. B replaces this file; keep the blueprint name and
the endpoint names below, other pages already link to them (PLAN.md section 9).
"""
from flask import Blueprint, render_template

bp = Blueprint("engagements", __name__)


@bp.route("/")
def index():
    return render_template("_coming_soon.html", module="Engagements", owner="B")


@bp.route("/new", methods=["GET", "POST"])
def new():
    # Called as /engagements/new?client_id=<id> from the client page.
    return render_template("_coming_soon.html", module="New engagement", owner="B")


@bp.route("/<int:engagement_id>")
def detail(engagement_id):
    return render_template("_coming_soon.html", module=f"Engagement #{engagement_id}", owner="B")
