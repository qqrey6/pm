"""Dashboard (DB-01 to DB-05). Owner: E.

PLACEHOLDER from A's skeleton. E replaces this file; keep the blueprint name and
the endpoint name `index` (PLAN.md section 9).
"""
from flask import Blueprint, render_template

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    return render_template("_coming_soon.html", module="Dashboard", owner="E")
