import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app, g, jsonify, redirect, request
from sqlalchemy import text

from app import db


PUBLIC_ENDPOINTS = {
    "api.health",
    "auth.legal",
    "auth.register",
    "auth.login",
    "auth.session_status",
    "auth.password_reset_request",
    "auth.password_reset_confirm",
}


def utc_now():
    return datetime.now(timezone.utc)


def as_utc_text(value):
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def digest_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_session(connection, user_id):
    token = secrets.token_urlsafe(32)
    csrf_token = _session_csrf_token(token)
    now = utc_now()
    expires_at = now + timedelta(
        seconds=current_app.config["SESSION_IDLE_TIMEOUT_SECONDS"]
    )
    connection.execute(
        text(
            """
            INSERT INTO auth_sessions
                (user_id, token_hash, csrf_token_hash, created_at,
                 last_activity_at, expires_at)
            VALUES
                (:user_id, :token_hash, :csrf_token_hash, :created_at,
                 :last_activity_at, :expires_at)
            """
        ),
        {
            "user_id": user_id,
            "token_hash": digest_token(token),
            "csrf_token_hash": digest_token(csrf_token),
            "created_at": as_utc_text(now),
            "last_activity_at": as_utc_text(now),
            "expires_at": as_utc_text(expires_at),
        },
    )
    return token, csrf_token


def _session_csrf_token(token):
    key = str(current_app.config["SECRET_KEY"]).encode("utf-8")
    message = b"valora-csrf:" + token.encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def _read_session(token):
    now = as_utc_text(utc_now())
    with db.engine.begin() as connection:
        row = connection.execute(
            text(
                """
                SELECT s.id AS session_id, s.user_id, s.csrf_token_hash,
                       s.expires_at, s.revoked_at, u.name, u.email, u.status
                FROM auth_sessions AS s
                JOIN users AS u ON u.id = s.user_id
                WHERE s.token_hash = :token_hash
                """
            ),
            {"token_hash": digest_token(token)},
        ).mappings().first()
        if row is None or row["revoked_at"] is not None:
            return None
        if row["expires_at"] <= now or row["status"] != "active":
            connection.execute(
                text(
                    """
                    UPDATE auth_sessions SET revoked_at = :now
                    WHERE id = :session_id AND revoked_at IS NULL
                    """
                ),
                {"now": now, "session_id": row["session_id"]},
            )
            return None

        expires_at = as_utc_text(
            utc_now()
            + timedelta(seconds=current_app.config["SESSION_IDLE_TIMEOUT_SECONDS"])
        )
        csrf_token = _session_csrf_token(token)
        csrf_token_hash = digest_token(csrf_token)
        connection.execute(
            text(
                """
                UPDATE auth_sessions
                SET last_activity_at = :now, expires_at = :expires_at,
                    csrf_token_hash = :csrf_token_hash
                WHERE id = :session_id AND revoked_at IS NULL
                """
            ),
            {
                "now": now,
                "expires_at": expires_at,
                "csrf_token_hash": csrf_token_hash,
                "session_id": row["session_id"],
            },
        )
        return {
            "session_id": row["session_id"],
            "user_id": row["user_id"],
            "csrf_token_hash": csrf_token_hash,
            "csrf_token": csrf_token,
            "user": {
                "id": row["user_id"],
                "name": row["name"],
                "email": row["email"],
            },
        }


def install_auth_middleware(app):
    @app.before_request
    def authenticate_api_request():
        g.auth_session = None
        g.auth_user = None
        g.clear_auth_cookie = False
        g.refresh_auth_cookie = False

        if not request.path.startswith("/api/") or request.method == "OPTIONS":
            return None

        allowed_hosts = current_app.config["ALLOWED_HOSTS"]
        if allowed_hosts and request.host.lower() not in allowed_hosts:
            return jsonify({"error": "Host não permitido."}), 400
        if current_app.config["HTTPS_ONLY"] and not request.is_secure:
            secure_url = request.url.replace("http://", "https://", 1)
            return redirect(secure_url, code=308)

        token = request.cookies.get(app.config["SESSION_COOKIE_NAME"])
        if token:
            session = _read_session(token)
            if session is None:
                g.clear_auth_cookie = True
            else:
                g.auth_session = session
                g.auth_user = session["user"]
                g.refresh_auth_cookie = True

        if request.endpoint in PUBLIC_ENDPOINTS:
            return None
        if g.auth_session is None:
            return jsonify({"error": "Autenticação necessária."}), 401
        if request.method not in {"GET", "HEAD"}:
            provided = request.headers.get("X-CSRF-Token", "")
            if not provided or not hmac.compare_digest(
                digest_token(provided), g.auth_session["csrf_token_hash"]
            ):
                return jsonify({"error": "Token de segurança inválido."}), 403
        return None

    @app.after_request
    def secure_api_response(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.path.startswith("/api/"):
            content_security_policy = (
                "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
                "form-action 'self'; object-src 'none'"
            )
        else:
            content_security_policy = (
                "default-src 'self'; base-uri 'self'; frame-ancestors 'none'; "
                "form-action 'self'; object-src 'none'; script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                "connect-src 'self'"
            )
        response.headers["Content-Security-Policy"] = content_security_policy
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            cookie_name = app.config["SESSION_COOKIE_NAME"]
            if getattr(g, "clear_auth_cookie", False):
                response.delete_cookie(
                    cookie_name,
                    path="/",
                    secure=app.config["SESSION_COOKIE_SECURE"],
                    httponly=True,
                    samesite=app.config["SESSION_COOKIE_SAMESITE"],
                )
            elif getattr(g, "refresh_auth_cookie", False):
                token = request.cookies.get(cookie_name)
                response.set_cookie(
                    cookie_name,
                    token,
                    max_age=app.config["SESSION_IDLE_TIMEOUT_SECONDS"],
                    httponly=True,
                    secure=app.config["SESSION_COOKIE_SECURE"],
                    samesite=app.config["SESSION_COOKIE_SAMESITE"],
                    path="/",
                )
        return response


def set_session_cookie(response, token):
    response.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        token,
        max_age=current_app.config["SESSION_IDLE_TIMEOUT_SECONDS"],
        httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        path="/",
    )
    return response


def clear_session_cookie(response):
    response.delete_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        path="/",
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        httponly=True,
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
    )
    g.clear_auth_cookie = False
    g.refresh_auth_cookie = False
    return response
