import hashlib
import json
import re
from datetime import timedelta

from flask import Response, current_app, g, jsonify, request
from sqlalchemy import text

from app import db
from app.auth.security import as_utc_text, utc_now


_MUTATION_PREFIXES = (
    "/api/cards",
    "/api/configuration",
    "/api/debts",
    "/api/expenses",
    "/api/goals",
    "/api/incomes",
    "/api/investments",
)
_KEY_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,200}$")
_RETAIN_FOR = timedelta(days=30)
_MAX_CACHED_RESPONSE_BYTES = 1024 * 1024


def _request_fingerprint():
    payload = request.get_json(silent=True)
    if payload is not None:
        body = json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    else:
        body = request.get_data(cache=True)
    material = "\0".join(
        (request.method, request.full_path.rstrip("?"), body.decode("utf-8", "replace"))
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _key_hash(user_id, method, path, key_material):
    material = "\0".join((str(user_id), method, path, key_material))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def install_idempotency_middleware(app):
    @app.before_request
    def replay_duplicate_mutations():
        if (
            request.method not in {"POST", "PUT", "PATCH", "DELETE"}
            or not any(request.path.startswith(prefix) for prefix in _MUTATION_PREFIXES)
            or g.get("auth_user") is None
        ):
            return None

        user_id = g.auth_user["id"]
        method = request.method
        path = request.full_path.rstrip("?")
        request_hash = _request_fingerprint()
        provided_key = request.headers.get("Idempotency-Key")
        if provided_key is None:
            return None
        if not _KEY_PATTERN.fullmatch(provided_key):
            return jsonify({"error": "Chave de idempotência inválida."}), 400

        key_material = f"client:{provided_key}"
        key_hash = _key_hash(user_id, method, path, key_material)
        now = utc_now()
        now_text = as_utc_text(now)
        expires_before = as_utc_text(now - _RETAIN_FOR)

        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "DELETE FROM idempotency_requests "
                    "WHERE created_at < :retention_cutoff"
                ),
                {"retention_cutoff": as_utc_text(now - _RETAIN_FOR)},
            )
            existing = connection.execute(
                text(
                    """
                    SELECT request_hash, created_at, response_status,
                           response_content_type, response_body
                    FROM idempotency_requests
                    WHERE user_id = :user_id AND key_hash = :key_hash
                    """
                ),
                {"user_id": user_id, "key_hash": key_hash},
            ).mappings().first()

            if existing and existing["created_at"] < expires_before:
                connection.execute(
                    text(
                        """
                        DELETE FROM idempotency_requests
                        WHERE user_id = :user_id AND key_hash = :key_hash
                        """
                    ),
                    {"user_id": user_id, "key_hash": key_hash},
                )
                existing = None

            if existing:
                if existing["request_hash"] != request_hash:
                    return jsonify(
                        {"error": "A chave de idempotência já foi usada em outra solicitação."}
                    ), 409
                if existing["response_status"] is None:
                    return jsonify(
                        {"error": "Solicitação equivalente ainda está em processamento."}
                    ), 409
                replay = Response(
                    existing["response_body"],
                    status=existing["response_status"],
                    content_type=existing["response_content_type"],
                )
                replay.headers["Idempotency-Replayed"] = "true"
                return replay

            connection.execute(
                text(
                    """
                    INSERT INTO idempotency_requests
                        (user_id, key_hash, request_hash, created_at)
                    VALUES (:user_id, :key_hash, :request_hash, :created_at)
                    """
                ),
                {
                    "user_id": user_id,
                    "key_hash": key_hash,
                    "request_hash": request_hash,
                    "created_at": now_text,
                },
            )

        g.idempotency_record = (user_id, key_hash)

    @app.after_request
    def store_idempotent_response(response):
        record = g.get("idempotency_record")
        if record is None or response.status_code >= 500:
            return response

        body = response.get_data()
        if len(body) > _MAX_CACHED_RESPONSE_BYTES:
            current_app.logger.warning(
                "Resposta de mutação excedeu o limite de cache de idempotência."
            )
            return response

        user_id, key_hash = record
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE idempotency_requests
                    SET response_status = :status,
                        response_content_type = :content_type,
                        response_body = :body
                    WHERE user_id = :user_id AND key_hash = :key_hash
                    """
                ),
                {
                    "status": response.status_code,
                    "content_type": response.content_type,
                    "body": body,
                    "user_id": user_id,
                    "key_hash": key_hash,
                },
            )
        return response
