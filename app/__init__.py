"""Application factory. Owner: A."""
import os

from flask import Flask, redirect, request, url_for
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app import constants
from app.models import db

# Pages that work without picking a user first.
PUBLIC_ENDPOINTS = {"auth.switch_user", "static"}


@event.listens_for(Engine, "connect")
def _sqlite_foreign_keys(dbapi_connection, connection_record):
    # SQLite ignores foreign keys unless this is switched on per connection.
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object("config.Config")
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    from app.auth.routes import bp as auth_bp
    from app.clients.routes import bp as clients_bp
    from app.dashboard.routes import bp as dashboard_bp
    from app.engagements.routes import bp as engagements_bp
    from app.planner.routes import bp as planner_bp
    from app.tax.routes import bp as tax_bp
    from app.timesheets.routes import bp as timesheets_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(clients_bp, url_prefix="/clients")
    app.register_blueprint(engagements_bp, url_prefix="/engagements")
    app.register_blueprint(tax_bp, url_prefix="/tax")
    app.register_blueprint(planner_bp, url_prefix="/planner")
    app.register_blueprint(timesheets_bp, url_prefix="/timesheets")

    from app.services.common import current_user, today

    @app.before_request
    def require_user():
        # Every page except /switch-user needs a selected user (server-side check).
        if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
            return None
        if current_user() is None:
            return redirect(url_for("auth.switch_user", next=request.path))
        return None

    @app.context_processor
    def inject_globals():
        return {"current_user": current_user(), "C": constants, "today": today()}

    @app.template_filter("d")
    def format_date(value):
        return value.strftime("%d %b %Y") if value else "–"

    @app.template_filter("dt")
    def format_datetime(value):
        return value.strftime("%d %b %Y %H:%M") if value else "–"

    @app.template_filter("h")
    def format_hours(value):
        return f"{(value or 0):.1f}h"

    @app.template_filter("rm")
    def format_money(value):
        return f"RM {(value or 0):,.2f}"

    @app.template_filter("label")
    def format_label(value):
        return (value or "").replace("_", " ").capitalize()

    return app
