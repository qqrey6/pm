"""Timesheets and time costing (TS-01 to TS-05). Owner: D.

PLACEHOLDER from A's skeleton. D replaces this file; keep the blueprint name and
the endpoint names (PLAN.md section 9). The navbar links to index and review.
"""
from flask import Blueprint, render_template

bp = Blueprint("timesheets", __name__)


@bp.route("/")
def index():
    return render_template("_coming_soon.html", module="My timesheets", owner="D")


@bp.route("/review")
def review():
    return render_template("_coming_soon.html", module="Timesheet review", owner="D")
