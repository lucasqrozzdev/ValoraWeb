from flask import Blueprint, current_app, g, jsonify, request

from app import db
from app.backup import BackupError, create_backup, purge_backups
from app.auth.legal import legal_documents
from app.auth.security import clear_session_cookie, set_session_cookie
from app.auth.service import (
    AuthError,
    authenticate_user,
    close_user_account,
    confirm_password_reset,
    export_user_data,
    register_user,
    request_password_reset,
    revoke_session,
)


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AuthError("Envie um objeto JSON válido.")
    return payload


def _session_response(session, status_code=200):
    g.clear_auth_cookie = False
    g.refresh_auth_cookie = False
    response = jsonify(
        {
            "user": session.user,
            "csrf_token": session.csrf_token,
        }
    )
    return set_session_cookie(response, session.token), status_code


@auth_bp.get("/legal")
def legal():
    return jsonify(legal_documents())


@auth_bp.post("/register")
def register():
    session = register_user(_payload())
    return _session_response(session, status_code=201)


@auth_bp.post("/login")
def login():
    payload = _payload()
    session = authenticate_user(payload.get("email"), payload.get("password"))
    return _session_response(session)


@auth_bp.get("/session")
def session_status():
    if g.auth_session is None:
        return jsonify({"authenticated": False})
    return jsonify(
        {
            "authenticated": True,
            "user": g.auth_user,
            "csrf_token": g.auth_session["csrf_token"],
        }
    )


@auth_bp.get("/export")
def export_data():
    response = jsonify(export_user_data(g.auth_user["id"]))
    response.headers["Content-Disposition"] = (
        'attachment; filename="valora-dados.json"'
    )
    return response


@auth_bp.post("/close")
def close_account():
    close_user_account(g.auth_user["id"], _payload().get("password"))
    backup_cleanup_complete = True
    try:
        backup_dir = current_app.config["BACKUP_DIR"]
        purge_backups(backup_dir)
        create_backup(db.engine, backup_dir)
    except (BackupError, OSError):
        current_app.logger.error(
            "Limpeza de backup pendente após encerramento de conta."
        )
        backup_cleanup_complete = False

    response = jsonify(
        {
            "closed": True,
            "backup_cleanup_complete": backup_cleanup_complete,
        }
    )
    clear_session_cookie(response)
    return response, 200 if backup_cleanup_complete else 202


@auth_bp.post("/logout")
def logout():
    revoke_session(g.auth_session["session_id"])
    response = jsonify({"message": "Sessão encerrada."})
    return clear_session_cookie(response)


@auth_bp.post("/password-reset/request")
def password_reset_request():
    request_password_reset(_payload().get("email"))
    return jsonify({"message": "Se houver uma conta com este e-mail, enviaremos as instruções."}), 202


@auth_bp.post("/password-reset/confirm")
def password_reset_confirm():
    payload = _payload()
    confirm_password_reset(
        payload.get("token"),
        payload.get("password"),
        payload.get("confirmation"),
    )
    response = jsonify({"message": "Senha redefinida. Entre com a nova senha."})
    return clear_session_cookie(response)
