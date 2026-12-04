import hashlib
import logging
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash

from app import db
from app.auth.security import as_utc_text, utc_now
from app.auth.service import LOCKED_CREDENTIALS, RESET_CONFIRMATION


def register(client, **overrides):
    payload = {
        "name": "Ana Silva",
        "email": "ana@example.com",
        "password": "Financeiro8",
        "confirmation": "Financeiro8",
        "accepted_terms": True,
    }
    payload.update(overrides)
    return client.post("/api/auth/register", json=payload)


def user_row(app, email="ana@example.com"):
    with app.app_context():
        with db.engine.connect() as connection:
            return connection.execute(
                text(
                    """
                    SELECT id, name, email, password_hash, terms_accepted_at,
                           terms_version, privacy_version
                    FROM users WHERE email_normalized = :email
                    """
                ),
                {"email": email.casefold()},
            ).mappings().one()


class CapturingEmailSender:
    def __init__(self):
        self.messages = []

    def send_password_reset(self, recipient, reset_url):
        self.messages.append((recipient, reset_url))


def token_from_url(url):
    return parse_qs(urlparse(url).query)["reset_token"][0]


def test_registration_hashes_password_records_consent_and_starts_session(app, client):
    response = register(client)

    assert response.status_code == 201
    assert response.json["user"] == {
        "id": 1,
        "name": "Ana Silva",
        "email": "ana@example.com",
    }
    assert response.json["csrf_token"]
    assert client.get_cookie("valora_session").value

    row = user_row(app)
    assert row["password_hash"] != "Financeiro8"
    assert row["password_hash"].startswith("scrypt:32768:8:1$")
    assert check_password_hash(row["password_hash"], "Financeiro8")
    assert row["terms_accepted_at"].endswith("Z")
    assert row["terms_version"] == "draft-1.0"
    assert row["privacy_version"] == "draft-1.0"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"name": " "}, "name"),
        ({"name": "A" * 121}, "name"),
        ({"email": "ana.example.com"}, "email"),
        ({"password": "Short7", "confirmation": "Short7"}, "password"),
        ({"password": "SomenteLetras", "confirmation": "SomenteLetras"}, "password"),
        ({"password": "12345678", "confirmation": "12345678"}, "password"),
        ({"confirmation": "Different8"}, "confirmation"),
        ({"confirmation": None}, "confirmation"),
        ({"accepted_terms": False}, "accepted_terms"),
    ],
)
def test_registration_rejects_invalid_data_without_creating_user(
    app, client, overrides, field
):
    response = register(client, **overrides)

    assert response.status_code == 400
    assert response.json["field"] == field
    with app.app_context():
        assert db.engine.connect().execute(
            text("SELECT COUNT(*) FROM users")
        ).scalar_one() == 0


def test_registration_is_case_insensitive_and_duplicate_message_guides_user(client):
    assert register(client).status_code == 201

    response = register(client, email="ANA@EXAMPLE.COM")

    assert response.status_code == 409
    assert response.json["field"] == "email"
    assert "login" in response.json["error"].lower()
    assert "senha" in response.json["error"].lower()


def test_registration_rolls_back_user_if_session_creation_fails(app, client):
    with app.app_context():
        with db.engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TRIGGER reject_auth_session BEFORE INSERT ON auth_sessions
                BEGIN SELECT RAISE(ABORT, 'test failure'); END
                """
            )

    with pytest.raises(IntegrityError):
        register(client)

    with app.app_context():
        assert db.engine.connect().execute(
            text("SELECT COUNT(*) FROM users")
        ).scalar_one() == 0


def test_login_uses_same_generic_error_for_unknown_email_and_bad_password(client):
    assert register(client).status_code == 201
    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "WrongPassword8"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword8"},
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json == unknown_email.json == {
        "error": "E-mail ou senha inválidos."
    }


def test_api_is_protected_logout_revokes_server_session_and_disables_cache(client):
    assert client.get("/api/financial/anything").status_code == 401
    response = register(client)
    csrf_token = response.json["csrf_token"]
    old_session_token = client.get_cookie("valora_session").value
    assert response.headers["Cache-Control"] == "no-store"

    session_response = client.get("/api/auth/session")
    assert session_response.json["authenticated"] is True
    assert session_response.json["csrf_token"] == csrf_token
    missing_csrf = client.post("/api/auth/logout", json={})
    assert missing_csrf.status_code == 403
    logout_response = client.post(
        "/api/auth/logout",
        json={},
        headers={"X-CSRF-Token": session_response.json["csrf_token"]},
    )
    assert logout_response.status_code == 200
    assert logout_response.headers.get("Set-Cookie", "").startswith(
        "valora_session=;"
    )
    assert client.get("/api/financial/anything").status_code == 401

    replay_client = client.application.test_client()
    replay_client.set_cookie("valora_session", old_session_token)
    assert replay_client.get("/api/auth/session").json["authenticated"] is False


def test_switching_accounts_does_not_expose_the_previous_users_finances(client):
    first_session = register(client)
    first_csrf = first_session.json["csrf_token"]
    configuration = client.get("/api/configuration").json
    today = configuration["preferences"]["current_date"]
    account = client.post(
        "/api/configuration/accounts",
        headers={"X-CSRF-Token": first_csrf},
        json={
            "name": "Conta da primeira pessoa",
            "kind": "account",
            "opening_balance_cents": 0,
            "opening_balance_date": today,
        },
    )
    assert account.status_code == 201
    income = client.post(
        "/api/incomes",
        headers={"X-CSRF-Token": first_csrf},
        json={
            "description": "Receita privada",
            "amount_cents": 12345,
            "expected_date": today,
            "category_id": next(
                item["id"]
                for item in configuration["categories"]
                if item["nature"] == "income" and item["active"]
            ),
            "origin_id": configuration["income_origins"][0]["id"],
            "account_id": account.json["id"],
            "status": "pending",
            "received_date": None,
        },
    )
    assert income.status_code == 201, income.json
    first_user_incomes = client.get("/api/incomes").json["items"]
    assert first_user_incomes[0]["description"] == "Receita privada"

    second_client = client.application.test_client()
    register(second_client, email="bia@example.com")
    logout_response = client.post(
        "/api/auth/logout",
        json={},
        headers={"X-CSRF-Token": first_csrf},
    )
    assert logout_response.status_code == 200
    login_response = client.post(
        "/api/auth/login",
        json={"email": "bia@example.com", "password": "Financeiro8"},
    )

    assert login_response.status_code == 200
    assert login_response.json["user"]["email"] == "bia@example.com"
    assert client.get("/api/incomes").json["items"] == []


def test_session_expires_after_inactivity_and_invalidates_server_token(app, client):
    register(client)
    token = client.get_cookie("valora_session").value
    expired_at = as_utc_text(utc_now() - timedelta(days=365))
    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE auth_sessions SET expires_at = :expires_at "
                    "WHERE token_hash = :token_hash"
                ),
                {
                    "expires_at": expired_at,
                    "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                },
            )

    response = client.get("/api/auth/session")
    assert response.json["authenticated"] is False
    assert "valora_session=;" in response.headers.get("Set-Cookie", "")

    replay_client = client.application.test_client()
    replay_client.set_cookie("valora_session", token)
    assert replay_client.get("/api/financial/anything").status_code == 401


def test_fifth_login_failure_locks_account_and_sixth_attempt_is_refused(
    app, client
):
    register(client)
    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"email": "ana@example.com", "password": "WrongPassword8"},
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "Financeiro8"},
    )
    assert blocked.status_code == 429
    assert blocked.json["error"] == LOCKED_CREDENTIALS
    assert blocked.json["retry_after"] > 0

    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text("UPDATE auth_login_locks SET locked_until = :expired"),
                {"expired": as_utc_text(utc_now() - timedelta(days=365))},
            )
    restored = client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "Financeiro8"},
    )
    assert restored.status_code == 200


def test_reset_request_is_generic_stores_only_hash_and_replaces_previous_token(
    app, client
):
    sender = CapturingEmailSender()
    app.config["EMAIL_SENDER"] = sender
    register(client)

    known = client.post(
        "/api/auth/password-reset/request", json={"email": "ana@example.com"}
    )
    unknown = client.post(
        "/api/auth/password-reset/request", json={"email": "other@example.com"}
    )
    assert known.status_code == unknown.status_code == 202
    assert known.json == unknown.json == {"message": RESET_CONFIRMATION}
    assert len(sender.messages) == 1
    first_token = token_from_url(sender.messages[-1][1])

    client.post(
        "/api/auth/password-reset/request", json={"email": "ana@example.com"}
    )
    second_token = token_from_url(sender.messages[-1][1])
    assert first_token != second_token

    with app.app_context():
        with db.engine.connect() as connection:
            tokens = connection.execute(
                text(
                    """
                    SELECT token_hash, invalidated_at, used_at
                    FROM password_reset_tokens ORDER BY id
                    """
                )
            ).mappings().all()
    assert tokens[0]["token_hash"] == hashlib.sha256(first_token.encode()).hexdigest()
    assert tokens[0]["invalidated_at"] is not None
    assert tokens[0]["token_hash"] != first_token

    rejected = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": first_token,
            "password": "NovaSenha8",
            "confirmation": "NovaSenha8",
        },
    )
    assert rejected.status_code == 400

    old_token = client.get_cookie("valora_session").value
    changed = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": second_token,
            "password": "NovaSenha8",
            "confirmation": "NovaSenha8",
        },
    )
    assert changed.status_code == 200
    assert client.get_cookie("valora_session") is None
    with app.app_context():
        assert check_password_hash(user_row(app)["password_hash"], "NovaSenha8")
        with db.engine.connect() as connection:
            assert connection.execute(
                text(
                    "SELECT used_at FROM password_reset_tokens "
                    "WHERE token_hash = :token_hash"
                ),
                {"token_hash": hashlib.sha256(second_token.encode()).hexdigest()},
            ).scalar_one()

    replay_client = client.application.test_client()
    replay_client.set_cookie("valora_session", old_token)
    assert replay_client.get("/api/auth/session").json["authenticated"] is False
    reused = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": second_token,
            "password": "OutraSenha9",
            "confirmation": "OutraSenha9",
        },
    )
    assert reused.status_code == 400
    assert client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "Financeiro8"},
    ).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "NovaSenha8"},
    ).status_code == 200


def test_default_mailer_does_not_log_email_or_reset_token(app, client, caplog):
    register(client)

    with caplog.at_level(logging.INFO, logger="app"):
        response = client.post(
            "/api/auth/password-reset/request",
            json={"email": "ana@example.com"},
        )

    assert response.status_code == 202
    assert "remetente de e-mail simulado" in caplog.text.lower()
    assert "ana@example.com" not in caplog.text
    assert "reset_token" not in caplog.text
    assert "Financeiro8" not in caplog.text


def test_security_events_record_authentication_and_reset_activity(app, client):
    register(client)
    client.post(
        "/api/auth/login",
        json={"email": "ana@example.com", "password": "Errada8"},
    )
    client.post(
        "/api/auth/password-reset/request",
        json={"email": "ana@example.com"},
    )

    with app.app_context():
        with db.engine.connect() as connection:
            events = connection.execute(
                text("SELECT event_type FROM security_events")
            ).scalars().all()

    assert events.count("registration_succeeded") == 1
    assert events.count("login_failed") == 1
    assert events.count("password_reset_requested") == 1


def test_expired_reset_token_is_rejected_without_changing_password(app, client):
    sender = CapturingEmailSender()
    app.config["EMAIL_SENDER"] = sender
    register(client)
    client.post(
        "/api/auth/password-reset/request", json={"email": "ana@example.com"}
    )
    token = token_from_url(sender.messages[0][1])
    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE password_reset_tokens SET expires_at = :expired "
                    "WHERE token_hash = :token_hash"
                ),
                {
                    "expired": as_utc_text(utc_now() - timedelta(days=365)),
                    "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                },
            )

    response = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": token,
            "password": "NovaSenha8",
            "confirmation": "NovaSenha8",
        },
    )
    assert response.status_code == 400
    assert check_password_hash(user_row(app)["password_hash"], "Financeiro8")


def test_legal_documents_are_readable_and_versions_match_registration(app, client):
    response = client.get("/api/auth/legal")

    assert response.status_code == 200
    assert response.json["terms"]["version"] == "draft-1.0"
    assert response.json["privacy"]["version"] == "draft-1.0"
    assert response.json["terms"]["paragraphs"]
    assert response.json["privacy"]["paragraphs"]
