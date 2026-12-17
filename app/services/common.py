"""Shared helpers (PLAN.md 8.1). Owner: A."""
from datetime import date, timedelta
from functools import wraps

from flask import current_app, flash, g, redirect, request, session, url_for

from app.models import User, db


def today() -> date:
    """Today's date. Use this everywhere instead of date.today()."""
    fixed = current_app.config.get("DEMO_TODAY")
    if fixed:
        return date.fromisoformat(fixed)
    return date.today()


def week_start(d: date) -> date:
    """Monday of the week that contains d."""
    return d - timedelta(days=d.weekday())


def current_user():
    """The user picked on /switch-user, or None."""
    uid = session.get("user_id")
    # Cache per request, keyed on the session's user id so a switch is never missed.
    if g.get("current_user_id", object()) != uid:
        user = db.session.get(User, uid) if uid else None
        if user is not None and not user.is_active:
            user = None
        g.current_user = user
        g.current_user_id = uid
    return g.current_user


def _back():
    return redirect(request.referrer or url_for("dashboard.index"))


def login_required(view):
    """Redirect to /switch-user when no user is selected.

    create_app() already applies this check to every page, so modules do not
    have to add it; it is here for code that wants to be explicit.
    """
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("auth.switch_user", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def role_required(*roles):
    """Allow the view only for the given roles, e.g. @role_required("manager", "partner").

    Checked on the server, so a direct POST is blocked too.
    """
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                return redirect(url_for("auth.switch_user", next=request.path))
            if user.role not in roles:
                flash(f"Only {' / '.join(roles)} can do this. You are signed in as {user.role}.", "danger")
                return _back()
            return view(*args, **kwargs)
        return wrapper
    return decorator


def parse_date(value):
    """'YYYY-MM-DD' from a form -> date, or None if empty. Raises ValueError if malformed."""
    value = (value or "").strip()
    return date.fromisoformat(value) if value else None
