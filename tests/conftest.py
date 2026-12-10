"""Shared pytest fixtures. Owner: A. Every module's tests can use these."""
import pytest

from app import create_app
from app.models import User, db
from seed import seed_all


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",  # in-memory, fresh per test
        "DEMO_TODAY": "2026-12-16",              # fixed date so results never drift
    })
    with app.app_context():
        db.create_all()
        seed_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, name):
    """Act as a seeded user, e.g. login(client, "Nurul Aisyah binti Rahman")."""
    user = User.query.filter_by(name=name).one()
    with client.session_transaction() as s:
        s["user_id"] = user.id
    return user


@pytest.fixture
def as_nurul(client):
    login(client, "Nurul Aisyah binti Rahman")
    return client
