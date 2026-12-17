from flask import Blueprint, render_template

from app.services import common, dashboard

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@common.login_required
def index():
    data = dashboard.get_dashboard_data()
    return render_template("dashboard/index.html", data=data)