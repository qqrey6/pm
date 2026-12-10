"""Switch user (prototype login). Owner: A.

The prototype stores no passwords: you pick who you are acting as. A real
deployment would replace this with proper authentication (see the security plan).
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.models import User, db

bp = Blueprint("auth", __name__)


@bp.route("/switch-user", methods=["GET", "POST"])
def switch_user():
    next_url = request.values.get("next") or ""
    if not next_url.startswith("/") or next_url.startswith("//") or next_url.startswith("/switch-user"):
        next_url = ""  # only allow local redirects, and never loop back here
    if request.method == "POST":
        user = db.session.get(User, request.form.get("user_id", type=int))
        if user is None or not user.is_active:
            flash("Please choose a user.", "danger")
        else:
            session.clear()
            session["user_id"] = user.id
            flash(f"You are now acting as {user.name} ({user.role}).", "info")
            return redirect(next_url or url_for("dashboard.index"))
    users = User.query.filter_by(is_active=True).order_by(User.role, User.name).all()
    return render_template("auth/switch_user.html", users=users, next_url=next_url)
