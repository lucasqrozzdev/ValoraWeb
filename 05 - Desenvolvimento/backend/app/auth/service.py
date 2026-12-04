import hashlib
import json
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import quote

from flask import current_app
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from app.auth.legal import PRIVACY, TERMS
from app.auth.security import as_utc_text, digest_token, issue_session, utc_now


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_HASH_METHOD = "scrypt:32768:8:1"
DUMMY_PASSWORD_HASH = generate_password_hash(
    "valora-dummy-password-never-used", method=PASSWORD_HASH_METHOD
)
INVALID_CREDENTIALS = "E-mail ou senha inválidos."
LOCKED_CREDENTIALS = "E-mail ou senha inválidos. Aguarde antes de tentar novamente."
RESET_CONFIRMATION = "Se houver uma conta com este e-mail, enviaremos as instruções."


class AuthError(Exception):
    def __init__(self, message, status_code=400, field=None, retry_after=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.field = field
        self.retry_after = retry_after


@dataclass(frozen=True)
class AuthenticatedSession:
    token: str
    csrf_token: str
    user: dict


def normalize_email(email):
    return email.strip().casefold()


def valid_email(email):
    return bool(EMAIL_PATTERN.fullmatch(email))


def _password_error(password, confirmation):
    if not isinstance(password, str):
        return "Informe uma senha válida."
    length = len(password)
    if length < 8 or length > 128:
        return "A senha deve ter entre 8 e 128 caracteres."
    if not any(character.isalpha() for character in password):
        return "A senha deve conter ao menos uma letra."
    if not any(character.isdecimal() for character in password):
        return "A senha deve conter ao menos um número."
    if password != confirmation:
        return "A confirmação deve ser idêntica à senha."
    return None


def _public_user(row):
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


def _login_email_hash(normalized_email):
    return hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()


def _new_authenticated_session(connection, user_id):
    token, csrf_token = issue_session(connection, user_id)
    row = connection.execute(
        text("SELECT id, name, email FROM users WHERE id = :user_id"),
        {"user_id": user_id},
    ).mappings().one()
    return AuthenticatedSession(token, csrf_token, _public_user(row))


def _record_security_event(connection, actor_ref, event_type):
    connection.execute(
        text(
            """
            INSERT INTO security_events (actor_ref, event_type)
            VALUES (:actor_ref, :event_type)
            """
        ),
        {"actor_ref": actor_ref, "event_type": event_type},
    )


def register_user(payload):
    name = payload.get("name")
    email = payload.get("email")
    password = payload.get("password")
    confirmation = payload.get("confirmation")

    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
        raise AuthError("Informe um nome com até 120 caracteres.", field="name")
    if not isinstance(email, str):
        raise AuthError("Informe um e-mail válido.", field="email")
    normalized_email = normalize_email(email)
    if not valid_email(normalized_email):
        raise AuthError("Informe um e-mail válido.", field="email")
    password_error = _password_error(password, confirmation)
    if password_error:
        field = "confirmation" if isinstance(password, str) and password != confirmation else "password"
        raise AuthError(password_error, field=field)
    if payload.get("accepted_terms") is not True:
        raise AuthError("É necessário aceitar os termos e a política de privacidade.", field="accepted_terms")

    password_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
    accepted_at = as_utc_text(utc_now())
    user_data = {
        "name": name.strip(),
        "email": email.strip(),
        "email_normalized": normalized_email,
        "password_hash": password_hash,
        "terms_accepted_at": accepted_at,
        "terms_version": TERMS["version"],
        "privacy_version": PRIVACY["version"],
    }

    try:
        with db.engine.begin() as connection:
            result = connection.execute(
                text(
                    """
                    INSERT INTO users
                        (name, email, email_normalized, password_hash,
                         terms_accepted_at, terms_version, privacy_version)
                    VALUES
                        (:name, :email, :email_normalized, :password_hash,
                         :terms_accepted_at, :terms_version, :privacy_version)
                    """
                ),
                user_data,
            )
            user_id = result.lastrowid
            from app.configuration.defaults import seed_initial_catalogs

            seed_initial_catalogs(connection, user_id)
            connection.execute(
                text(
                    """
                    INSERT INTO audit_events
                        (user_id, entity_type, entity_id, action, after_json)
                    VALUES (:user_id, 'users', :user_id, 'create', :after_json)
                    """
                ),
                {
                    "user_id": user_id,
                    "after_json": json.dumps(
                        {
                            "name": user_data["name"],
                            "email": user_data["email"],
                            "terms_version": user_data["terms_version"],
                            "privacy_version": user_data["privacy_version"],
                            "terms_accepted_at": accepted_at,
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                },
            )
            _record_security_event(connection, f"user:{user_id}", "registration_succeeded")
            session = _new_authenticated_session(connection, user_id)
    except IntegrityError as error:
        if "users.email_normalized" in str(error.orig):
            raise AuthError(
                "Este e-mail já está cadastrado. Use o login ou recupere sua senha.",
                status_code=409,
                field="email",
            ) from error
        raise
    return session


def _active_lock(connection, email_hash, now):
    row = connection.execute(
        text(
            "SELECT locked_until FROM auth_login_locks WHERE email_hash = :email_hash"
        ),
        {"email_hash": email_hash},
    ).mappings().first()
    if row and row["locked_until"] > now:
        return row["locked_until"]
    if row:
        connection.execute(
            text("DELETE FROM auth_login_locks WHERE email_hash = :email_hash"),
            {"email_hash": email_hash},
        )
    return None


def authenticate_user(email, password):
    safe_email = email if isinstance(email, str) else ""
    normalized_email = normalize_email(safe_email)
    email_hash = _login_email_hash(normalized_email)
    now = as_utc_text(utc_now())

    with db.engine.connect() as connection:
        lock_row = connection.execute(
            text(
                "SELECT locked_until FROM auth_login_locks WHERE email_hash = :email_hash"
            ),
            {"email_hash": email_hash},
        ).mappings().first()
    if lock_row and lock_row["locked_until"] > now:
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO auth_login_attempts (email_hash, outcome, attempted_at)
                    VALUES (:email_hash, 'blocked', :attempted_at)
                    """
                ),
                {"email_hash": email_hash, "attempted_at": now},
            )
            _record_security_event(
                connection, f"email:{email_hash}", "login_blocked"
            )
        seconds = max(
            1,
            int(
                (
                    datetime.fromisoformat(
                        lock_row["locked_until"].replace("Z", "+00:00")
                    )
                    - utc_now()
                ).total_seconds()
            ),
        )
        raise AuthError(LOCKED_CREDENTIALS, status_code=429, retry_after=seconds)

    with db.engine.connect() as connection:
        user = connection.execute(
            text(
                """
                SELECT id, name, email, password_hash
                FROM users
                WHERE email_normalized = :email AND status = 'active'
                """
            ),
            {"email": normalized_email},
        ).mappings().first()
    candidate_password = password if isinstance(password, str) else ""
    password_valid = check_password_hash(
        user["password_hash"] if user else DUMMY_PASSWORD_HASH, candidate_password
    )
    credentials_valid = user is not None and password_valid

    result_session = None
    locked_until = None
    with db.engine.begin() as connection:
        now = as_utc_text(utc_now())
        cleanup_before = as_utc_text(utc_now() - timedelta(days=30))
        connection.execute(
            text(
                "DELETE FROM auth_login_attempts WHERE attempted_at < :cutoff"
            ),
            {"cutoff": cleanup_before},
        )
        connection.execute(
            text("DELETE FROM auth_login_locks WHERE locked_until <= :now"),
            {"now": now},
        )
        active_lock = _active_lock(connection, email_hash, now)
        if active_lock:
            connection.execute(
                text(
                    """
                    INSERT INTO auth_login_attempts (email_hash, outcome, attempted_at)
                    VALUES (:email_hash, 'blocked', :attempted_at)
                    """
                ),
                {"email_hash": email_hash, "attempted_at": now},
            )
            _record_security_event(
                connection, f"email:{email_hash}", "login_blocked"
            )
            locked_until = active_lock
        elif credentials_valid:
            connection.execute(
                text(
                    """
                    INSERT INTO auth_login_attempts (email_hash, outcome, attempted_at)
                    VALUES (:email_hash, 'succeeded', :attempted_at)
                    """
                ),
                {"email_hash": email_hash, "attempted_at": now},
            )
            _record_security_event(
                connection, f"user:{user['id']}", "login_succeeded"
            )
            result_session = _new_authenticated_session(connection, user["id"])
        else:
            connection.execute(
                text(
                    """
                    INSERT INTO auth_login_attempts (email_hash, outcome, attempted_at)
                    VALUES (:email_hash, 'failed', :attempted_at)
                    """
                ),
                {"email_hash": email_hash, "attempted_at": now},
            )
            _record_security_event(
                connection, f"email:{email_hash}", "login_failed"
            )
            latest_success = connection.execute(
                text(
                    """
                    SELECT MAX(attempted_at) FROM auth_login_attempts
                    WHERE email_hash = :email_hash AND outcome = 'succeeded'
                    """
                ),
                {"email_hash": email_hash},
            ).scalar_one()
            cutoff = as_utc_text(
                utc_now()
                - timedelta(
                    seconds=current_app.config["LOGIN_FAILURE_WINDOW_SECONDS"]
                )
            )
            failures = connection.execute(
                text(
                    """
                    SELECT COUNT(*) FROM auth_login_attempts
                    WHERE email_hash = :email_hash
                      AND outcome = 'failed'
                      AND attempted_at >= :cutoff
                      AND (:latest_success IS NULL OR attempted_at > :latest_success)
                    """
                ),
                {
                    "email_hash": email_hash,
                    "cutoff": cutoff,
                    "latest_success": latest_success,
                },
            ).scalar_one()
            if failures >= current_app.config["LOGIN_FAILURE_LIMIT"]:
                locked_until = as_utc_text(
                    utc_now()
                    + timedelta(seconds=current_app.config["LOGIN_LOCK_SECONDS"])
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO auth_login_locks (email_hash, locked_until, created_at)
                        VALUES (:email_hash, :locked_until, :created_at)
                        ON CONFLICT(email_hash) DO UPDATE SET
                            locked_until = excluded.locked_until,
                            created_at = excluded.created_at
                        """
                    ),
                    {
                        "email_hash": email_hash,
                        "locked_until": locked_until,
                        "created_at": now,
                    },
                )
                _record_security_event(
                    connection, f"email:{email_hash}", "login_blocked"
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO auth_login_attempts
                            (email_hash, outcome, attempted_at)
                        VALUES (:email_hash, 'blocked', :attempted_at)
                        """
                    ),
                    {"email_hash": email_hash, "attempted_at": now},
                )

    if locked_until:
        if credentials_valid:
            seconds = max(
                1,
                int(
                    (
                        datetime.fromisoformat(
                            locked_until.replace("Z", "+00:00")
                        )
                        - utc_now()
                    ).total_seconds()
                ),
            )
            raise AuthError(
                LOCKED_CREDENTIALS, status_code=429, retry_after=seconds
            )
        if not credentials_valid:
            raise AuthError(INVALID_CREDENTIALS, status_code=401)
    if result_session is None:
        raise AuthError(INVALID_CREDENTIALS, status_code=401)
    return result_session


def request_password_reset(email):
    if not isinstance(email, str) or not valid_email(normalize_email(email)):
        raise AuthError("Informe um e-mail válido.", field="email")
    normalized_email = normalize_email(email)
    raw_token = secrets.token_urlsafe(32)
    now = utc_now()
    created_at = as_utc_text(now)
    expires_at = as_utc_text(now + timedelta(minutes=60))

    with db.engine.begin() as connection:
        _record_security_event(
            connection, f"email:{_login_email_hash(normalized_email)}",
            "password_reset_requested",
        )
        user = connection.execute(
            text(
                """
                SELECT id, email FROM users
                WHERE email_normalized = :email AND status = 'active'
                """
            ),
            {"email": normalized_email},
        ).mappings().first()
        if user:
            connection.execute(
                text(
                    """
                    UPDATE password_reset_tokens SET invalidated_at = :now
                    WHERE user_id = :user_id AND used_at IS NULL
                      AND invalidated_at IS NULL
                    """
                ),
                {"now": created_at, "user_id": user["id"]},
            )
            connection.execute(
                text(
                    """
                    INSERT INTO password_reset_tokens
                        (user_id, token_hash, created_at, expires_at)
                    VALUES (:user_id, :token_hash, :created_at, :expires_at)
                    """
                ),
                {
                    "user_id": user["id"],
                    "token_hash": digest_token(raw_token),
                    "created_at": created_at,
                    "expires_at": expires_at,
                },
            )

    if user:
        base_url = current_app.config["FRONTEND_BASE_URL"].rstrip("/")
        reset_url = f"{base_url}/?reset_token={quote(raw_token)}"
        current_app.config["EMAIL_SENDER"].send_password_reset(
            user["email"], reset_url
        )


def confirm_password_reset(token, password, confirmation):
    password_error = _password_error(password, confirmation)
    if password_error:
        field = "confirmation" if isinstance(password, str) and password != confirmation else "password"
        raise AuthError(password_error, field=field)
    if not isinstance(token, str) or not token or len(token) > 256:
        raise AuthError("Este link de redefinição é inválido ou expirou.", status_code=400)

    password_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
    now = as_utc_text(utc_now())
    token_hash = digest_token(token)
    with db.engine.begin() as connection:
        reset = connection.execute(
            text(
                """
                SELECT password_reset_tokens.id, password_reset_tokens.user_id
                FROM password_reset_tokens
                JOIN users ON users.id = password_reset_tokens.user_id
                WHERE password_reset_tokens.token_hash = :token_hash
                  AND password_reset_tokens.used_at IS NULL
                  AND password_reset_tokens.invalidated_at IS NULL
                  AND password_reset_tokens.expires_at > :now
                  AND users.status = 'active'
                """
            ),
            {"token_hash": token_hash, "now": now},
        ).mappings().first()
        if reset is None:
            raise AuthError(
                "Este link de redefinição é inválido ou expirou.", status_code=400
            )
        updated = connection.execute(
            text(
                """
                UPDATE password_reset_tokens SET used_at = :now
                WHERE id = :token_id AND used_at IS NULL
                  AND invalidated_at IS NULL AND expires_at > :now
                """
            ),
            {"now": now, "token_id": reset["id"]},
        )
        if updated.rowcount != 1:
            raise AuthError(
                "Este link de redefinição é inválido ou expirou.", status_code=400
            )
        connection.execute(
            text(
                """
                UPDATE users SET password_hash = :password_hash, updated_at = :now
                WHERE id = :user_id
                """
            ),
            {
                "password_hash": password_hash,
                "now": now,
                "user_id": reset["user_id"],
            },
        )
        connection.execute(
            text(
                """
                UPDATE auth_sessions SET revoked_at = :now
                WHERE user_id = :user_id AND revoked_at IS NULL
                """
            ),
            {"now": now, "user_id": reset["user_id"]},
        )
        _record_security_event(
            connection, f"user:{reset['user_id']}", "password_reset_completed"
        )


def revoke_session(session_id):
    now = as_utc_text(utc_now())
    with db.engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE auth_sessions SET revoked_at = :now
                WHERE id = :session_id AND revoked_at IS NULL
                """
            ),
            {"now": now, "session_id": session_id},
        )


def export_user_data(user_id):
    with db.engine.connect() as connection:
        user = connection.execute(
            text(
                """
                SELECT id, name, email, timezone, terms_accepted_at,
                       terms_version, privacy_version, created_at, updated_at
                FROM users WHERE id = :user_id
                """
            ),
            {"user_id": user_id},
        ).mappings().first()
        if user is None:
            raise AuthError("A conta não está disponível.", status_code=404)

        exported = {"profile": dict(user), "data": {}}
        excluded_tables = {
            "users",
            "auth_sessions",
            "password_reset_tokens",
            "idempotency_requests",
            "schema_migrations",
        }
        tables = connection.execute(
            text(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )
        ).scalars().all()
        email_hash = _login_email_hash(user["email"].casefold())
        for table in tables:
            if table in excluded_tables:
                continue
            quoted_table = '"' + table.replace('"', '""') + '"'
            columns = {
                row["name"]
                for row in connection.exec_driver_sql(
                    f"PRAGMA table_info({quoted_table})"
                ).mappings()
            }
            if "user_id" in columns:
                ordering = " ORDER BY id" if "id" in columns else ""
                rows = connection.execute(
                    text(
                        f"SELECT * FROM {quoted_table} "
                        f"WHERE user_id = :user_id{ordering}"
                    ),
                    {"user_id": user_id},
                ).mappings()
                exported["data"][table] = [dict(row) for row in rows]
            elif table == "auth_login_attempts":
                rows = connection.execute(
                    text(
                        """
                        SELECT outcome, attempted_at FROM auth_login_attempts
                        WHERE email_hash = :email_hash ORDER BY attempted_at
                        """
                    ),
                    {"email_hash": email_hash},
                ).mappings()
                exported["data"][table] = [dict(row) for row in rows]
            elif table == "auth_login_locks":
                row = connection.execute(
                    text(
                        """
                        SELECT locked_until, created_at FROM auth_login_locks
                        WHERE email_hash = :email_hash
                        """
                    ),
                    {"email_hash": email_hash},
                ).mappings().first()
                exported["data"][table] = [dict(row)] if row else []

        actor_refs = (f"user:{user_id}", f"email:{email_hash}")
        events = connection.execute(
            text(
                """
                SELECT event_type, occurred_at, details_json FROM security_events
                WHERE actor_ref IN (:user_ref, :email_ref)
                ORDER BY occurred_at
                """
            ),
            {"user_ref": actor_refs[0], "email_ref": actor_refs[1]},
        ).mappings()
        exported["data"]["security_events"] = [dict(row) for row in events]
        exported["exported_at"] = as_utc_text(utc_now())
        return exported


def _user_owned_delete_order(connection):
    table_names = {
        row[0]
        for row in connection.exec_driver_sql(
            """
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            """
        )
    }
    owned_tables = set()
    foreign_keys = {}
    for table in table_names:
        quoted_table = '"' + table.replace('"', '""') + '"'
        columns = {
            row["name"]
            for row in connection.exec_driver_sql(
                f"PRAGMA table_info({quoted_table})"
            ).mappings()
        }
        if table != "users" and "user_id" in columns:
            owned_tables.add(table)
            foreign_keys[table] = connection.exec_driver_sql(
                f"PRAGMA foreign_key_list({quoted_table})"
            ).mappings().all()

    children_by_parent = {table: set() for table in owned_tables}
    for child, references in foreign_keys.items():
        for reference in references:
            parent = reference["table"]
            if parent in owned_tables and parent != child:
                children_by_parent[parent].add(child)

    remaining = set(owned_tables)
    order = []
    while remaining:
        leaves = sorted(
            table
            for table in remaining
            if not any(
                child in remaining for child in children_by_parent[table]
            )
        )
        if not leaves:
            raise RuntimeError("Não foi possível ordenar tabelas para encerramento.")
        order.extend(leaves)
        remaining.difference_update(leaves)
    return order


def close_user_account(user_id, password):
    if not isinstance(password, str) or not password:
        raise AuthError("Informe sua senha para confirmar o encerramento.", field="password")

    with db.engine.begin() as connection:
        user = connection.execute(
            text(
                """
                SELECT email_normalized, password_hash
                FROM users WHERE id = :user_id
                """
            ),
            {"user_id": user_id},
        ).mappings().first()
        if user is None or not check_password_hash(user["password_hash"], password):
            raise AuthError("Senha incorreta.", status_code=403, field="password")

        email_hash = _login_email_hash(user["email_normalized"])
        connection.execute(
            text(
                """
                DELETE FROM auth_login_attempts WHERE email_hash = :email_hash
                """
            ),
            {"email_hash": email_hash},
        )
        connection.execute(
            text(
                "DELETE FROM auth_login_locks WHERE email_hash = :email_hash"
            ),
            {"email_hash": email_hash},
        )
        connection.execute(
            text(
                """
                DELETE FROM security_events
                WHERE actor_ref = :user_ref OR actor_ref = :email_ref
                """
            ),
            {
                "user_ref": f"user:{user_id}",
                "email_ref": f"email:{email_hash}",
            },
        )

        for table in _user_owned_delete_order(connection):
            quoted_table = '"' + table.replace('"', '""') + '"'
            connection.execute(
                text(f"DELETE FROM {quoted_table} WHERE user_id = :user_id"),
                {"user_id": user_id},
            )

        deleted = connection.execute(
            text("DELETE FROM users WHERE id = :user_id"),
            {"user_id": user_id},
        )
        if deleted.rowcount != 1:
            raise AuthError("Não foi possível encerrar a conta.", status_code=409)

        closure_ref = hashlib.sha256(
            f"{user_id}:{as_utc_text(utc_now())}".encode("utf-8")
        ).hexdigest()
        _record_security_event(
            connection, f"closed:{closure_ref}", "account_closed"
        )
