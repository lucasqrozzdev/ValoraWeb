from pathlib import Path

import pytest

from app import create_app, db
from app.migrations import upgrade_database


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_DIR = BACKEND_DIR / "migrations" / "versions"


@pytest.fixture
def app():
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        }
    )
    with application.app_context():
        upgrade_database(db.engine, MIGRATION_DIR)
        yield application
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def repository(app):
    from app.repositories import FinancialRepository

    return FinancialRepository()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user_ids(app, repository):
    first = repository.create(
        "users",
        None,
        {
            "name": "Ana",
            "email": "ANA@example.com",
            "password_hash": "hash-ana",
        },
    )
    second = repository.create(
        "users",
        None,
        {
            "name": "Bruno",
            "email": "bruno@example.com",
            "password_hash": "hash-bruno",
        },
    )
    return first["id"], second["id"]
