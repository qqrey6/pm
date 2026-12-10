"""App settings. Owner: A."""
import os


class Config:
    # Dev-only value for signing the session cookie. Not a real secret; set
    # AUDITFLOW_SECRET_KEY in the environment if this ever runs outside a laptop.
    SECRET_KEY = os.environ.get("AUDITFLOW_SECRET_KEY", "dev-only-not-a-secret")

    # Relative sqlite path -> <project>/instance/auditflow.db (Flask-SQLAlchemy 3).
    SQLALCHEMY_DATABASE_URI = os.environ.get("AUDITFLOW_DATABASE_URI", "sqlite:///auditflow.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Optional fixed "today" for tests and demo rehearsals, format YYYY-MM-DD.
    # Leave empty to use the real date. Always read it through common.today().
    DEMO_TODAY = os.environ.get("AUDITFLOW_DEMO_TODAY", "")
