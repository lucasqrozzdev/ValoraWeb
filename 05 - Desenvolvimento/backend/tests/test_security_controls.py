import json
import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import text

from app import create_app, db
from app.backup import create_backup


def register(client, email, password="Financeiro8"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": email.split("@")[0],
            "email": email,
            "password": password,
            "confirmation": password,
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"], response.json["csrf_token"]


def test_responses_have_security_headers_and_https_redirect(app, client):
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'none'",
        "Permissions-Policy": "camera=()",
        "Referrer-Policy": "no-referrer",
    }
    response = client.get("/api/health")
    for name, value in headers.items():
        assert response.headers[name].startswith(value)

    app.config.update(HTTPS_ONLY=True, ALLOWED_HOSTS=["localhost"])
    insecure = client.get("/api/health", base_url="http://localhost")
    assert insecure.status_code == 308
    assert insecure.headers["Location"] == "https://localhost/api/health"

    secure = client.get("/api/health", base_url="https://localhost")
    assert secure.status_code == 200
    assert secure.headers["Strict-Transport-Security"] == "max-age=31536000"

    app.config["SESSION_COOKIE_SECURE"] = True
    registered = client.post(
        "/api/auth/register",
        base_url="https://localhost",
        json={
            "name": "Teste",
            "email": "cookie@example.com",
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert registered.status_code == 201
    cookie = registered.headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=Lax" in cookie
    rejected_csrf = client.post(
        "/api/auth/logout",
        base_url="https://localhost",
        headers={"X-CSRF-Token": "invalid"},
        json={},
    )
    assert rejected_csrf.status_code == 403

def test_production_requires_explicit_secret_https_and_https_cors(monkeypatch):
    monkeypatch.setenv("VALORA_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValueError, match="SECRET_KEY"):
        create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})

    monkeypatch.setenv("SECRET_KEY", "s" * 48)
    monkeypatch.setenv("ALLOWED_HOSTS", "localhost")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173")
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})


def test_database_and_backup_cannot_be_configured_inside_public_static_folder():
    static_directory = Path(__file__).resolve().parents[1] / "app" / "static"
    with pytest.raises(ValueError, match="BACKUP_DIR"):
        create_app(
            {
                "BACKUP_DIR": str(static_directory / "backups"),
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
            }
        )
    with pytest.raises(ValueError, match="banco SQLite"):
        create_app(
            {
                "SQLALCHEMY_DATABASE_URI": (
                    "sqlite:///" + str(static_directory / "public.sqlite3")
                ),
            }
        )


def test_compiled_frontend_is_served_with_a_browser_compatible_policy(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    (tmp_path / "index.html").write_text("<html>Valora</html>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('Valora')", encoding="utf-8")
    application = create_app(
        {
            "FRONTEND_DIST_DIR": str(tmp_path),
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        }
    )

    client = application.test_client()
    page = client.get("/")
    script = client.get("/assets/app.js")
    income_page = client.get("/financeiro/receitas")
    dashboard_page = client.get("/dashboard")

    assert page.status_code == 200
    assert b"Valora" in page.data
    assert "'self'" in page.headers["Content-Security-Policy"]
    assert "default-src 'none'" not in page.headers["Content-Security-Policy"]
    assert script.status_code == 200
    assert b"console.log" in script.data
    assert income_page.status_code == 200
    assert b"Valora" in income_page.data
    assert dashboard_page.status_code == 200
    assert b"Valora" in dashboard_page.data

    with pytest.raises(ValueError, match="BACKUP_DIR"):
        create_app(
            {
                "FRONTEND_DIST_DIR": str(tmp_path),
                "BACKUP_DIR": str(tmp_path / "backups"),
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
            }
        )
    with pytest.raises(ValueError, match="banco SQLite"):
        create_app(
            {
                "FRONTEND_DIST_DIR": str(tmp_path),
                "SQLALCHEMY_DATABASE_URI": (
                    "sqlite:///" + str(tmp_path / "public.sqlite3")
                ),
            }
        )


def test_financial_mutation_replay_does_not_create_duplicate(app, client, repository):
    user_id, csrf_token = register(client, "idempotencia@example.com")
    payload = {
        "name": "Categoria reenvio",
        "nature": "expense",
    }
    headers = {
        "X-CSRF-Token": csrf_token,
        "Idempotency-Key": "category-submit-1",
    }

    first = client.post(
        "/api/configuration/categories", headers=headers, json=payload
    )
    replay = client.post(
        "/api/configuration/categories", headers=headers, json=payload
    )

    assert first.status_code == replay.status_code == 201
    assert first.json == replay.json
    assert replay.headers["Idempotency-Replayed"] == "true"
    assert len(
        [
            item
            for item in repository.list("categories", user_id)
            if item["name"] == payload["name"]
        ]
    ) == 1

    deleted = client.delete(
        f"/api/configuration/categories/{first.json['id']}",
        headers=headers,
        json={},
    )
    assert deleted.status_code == 200
    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE idempotency_requests
                    SET created_at = '2000-01-01T00:00:00.000000Z'
                    WHERE user_id = :user_id
                    """
                ),
                {"user_id": user_id},
            )
    expired_key = client.post(
        "/api/configuration/categories", headers=headers, json=payload
    )
    assert expired_key.status_code == 201
    assert "Idempotency-Replayed" not in expired_key.headers


def test_explicit_idempotency_key_cannot_be_reused_with_a_different_body(client):
    _, csrf_token = register(client, "chave@example.com")
    headers = {
        "X-CSRF-Token": csrf_token,
        "Idempotency-Key": "form-submit-1",
    }
    first = client.post(
        "/api/configuration/categories",
        headers=headers,
        json={"name": "Primeira", "nature": "expense"},
    )
    changed = client.post(
        "/api/configuration/categories",
        headers=headers,
        json={"name": "Segunda", "nature": "expense"},
    )

    assert first.status_code == 201
    assert changed.status_code == 409


def test_idempotency_keys_are_scoped_to_the_authenticated_user(client):
    first_user_id, first_csrf = register(client, "primeiro@example.com")
    second_client = client.application.test_client()
    second_user_id, second_csrf = register(second_client, "segundo@example.com")
    payload = {"name": "Categoria independente", "nature": "expense"}

    first = client.post(
        "/api/configuration/categories",
        headers={
            "X-CSRF-Token": first_csrf,
            "Idempotency-Key": "same-submit",
        },
        json=payload,
    )
    second = second_client.post(
        "/api/configuration/categories",
        headers={
            "X-CSRF-Token": second_csrf,
            "Idempotency-Key": "same-submit",
        },
        json=payload,
    )

    assert first.status_code == second.status_code == 201
    assert first.json["id"] != second.json["id"]
    assert "Idempotency-Replayed" not in second.headers
    with client.application.app_context():
        with db.engine.connect() as connection:
            owners = connection.execute(
                text(
                    """
                    SELECT user_id FROM categories
                    WHERE id IN (:first_id, :second_id)
                    ORDER BY user_id
                    """
                ),
                {"first_id": first.json["id"], "second_id": second.json["id"]},
            ).scalars().all()
    assert owners == [first_user_id, second_user_id]


def test_export_contains_only_authenticated_users_data_without_credentials(
    repository, client
):
    user_id, _ = register(client, "export@example.com")
    other_client = client.application.test_client()
    other_id, _ = register(other_client, "outro@example.com")
    repository.create(
        "categories",
        other_id,
        {"name": "Privado do outro usuário", "nature": "expense"},
    )

    response = client.get("/api/auth/export")

    assert response.status_code == 200
    assert response.headers["Content-Disposition"].endswith(
        'filename="valora-dados.json"'
    )
    exported = response.json
    exported_text = json.dumps(exported, ensure_ascii=False)
    assert exported["profile"]["id"] == user_id
    assert "password_hash" not in exported_text
    assert "auth_sessions" not in exported_text
    assert "Privado do outro usuário" not in exported_text
    assert all(
        item["user_id"] == user_id
        for item in exported["data"]["categories"]
    )


def test_close_account_requires_password_and_removes_only_owners_data(
    app, client, repository, tmp_path
):
    app.config["BACKUP_DIR"] = str(tmp_path / "backups")
    owner_id, csrf_token = register(client, "encerrar@example.com")
    other_client = app.test_client()
    other_id, _ = register(other_client, "preservar@example.com")
    owner_account = repository.create(
        "accounts",
        owner_id,
        {
            "name": "Conta a excluir",
            "kind": "account",
            "opening_balance_cents": 1000,
        },
    )
    other_account = repository.create(
        "accounts",
        other_id,
        {
            "name": "Conta preservada",
            "kind": "account",
            "opening_balance_cents": 2000,
        },
    )
    with app.app_context():
        previous_backup = create_backup(db.engine, app.config["BACKUP_DIR"])
    abandoned_backup = previous_backup.parent / (
        f".{previous_backup.name}." + "a" * 32 + ".tmp"
    )
    abandoned_backup.write_bytes(b"partial")

    rejected = client.post(
        "/api/auth/close",
        headers={"X-CSRF-Token": csrf_token},
        json={"password": "senha-incorreta"},
    )
    assert rejected.status_code == 403
    assert repository.get("accounts", owner_id, owner_account["id"])

    closed = client.post(
        "/api/auth/close",
        headers={"X-CSRF-Token": csrf_token},
        json={"password": "Financeiro8"},
    )

    assert closed.status_code == 200
    assert closed.json == {
        "closed": True,
        "backup_cleanup_complete": True,
    }
    assert not abandoned_backup.exists()
    assert client.get("/api/auth/session").json["authenticated"] is False
    with app.app_context():
        with db.engine.connect() as connection:
            assert connection.execute(
                text("SELECT COUNT(*) FROM users WHERE id = :id"),
                {"id": owner_id},
            ).scalar_one() == 0
            assert connection.execute(
                text("SELECT COUNT(*) FROM users WHERE id = :id"),
                {"id": other_id},
            ).scalar_one() == 1
            assert connection.execute(
                text(
                    "SELECT COUNT(*) FROM security_events "
                    "WHERE event_type = 'account_closed'"
                )
            ).scalar_one() == 1
    with sqlite3.connect(previous_backup) as backup:
        assert backup.execute(
            "SELECT COUNT(*) FROM users WHERE id = ?", (owner_id,)
        ).fetchone() == (0,)
        assert backup.execute(
            "SELECT COUNT(*) FROM accounts WHERE id = ? AND user_id = ?",
            (other_account["id"], other_id),
        ).fetchone() == (1,)
