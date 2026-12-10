"""Staff planner (SP-01 to SP-03). Owner: D.

PLACEHOLDER from A's skeleton. D replaces this file; keep the blueprint name and
the endpoint names (PLAN.md section 9).
"""
from flask import Blueprint, render_template

bp = Blueprint("planner", __name__)


@bp.route("/")
def index():
    return render_template("_coming_soon.html", module="Staff planner", owner="D")
