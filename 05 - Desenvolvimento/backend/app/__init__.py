import os
from pathlib import Path

from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from werkzeug.middleware.proxy_fix import ProxyFix


db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.logger.setLevel("INFO")
    os.makedirs(app.instance_path, exist_ok=True)
    if os.name != "nt":
        os.chmod(app.instance_path, 0o700)

    environment = os.getenv("VALORA_ENV", "development").strip().lower()
    production = environment == "production"
    secret_key = os.getenv("SECRET_KEY")
    secure_cookie = os.getenv(
        "SESSION_COOKIE_SECURE", "true" if production else "false"
    ).lower() == "true"
    https_only = os.getenv("HTTPS_ONLY", "true" if production else "false").lower() == "true"
    allowed_hosts = [
        host.strip().lower()
        for host in os.getenv("ALLOWED_HOSTS", "").split(",")
        if host.strip()
    ]
    try:
        trusted_proxy_count = int(os.getenv("TRUSTED_PROXY_COUNT", "0"))
    except ValueError as error:
        raise ValueError("TRUSTED_PROXY_COUNT deve ser um inteiro não negativo.") from error

    default_database = f"sqlite:///{os.path.join(app.instance_path, 'valora.sqlite3')}"
    cors_origins = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    app.config.from_mapping(
        SECRET_KEY=secret_key or os.urandom(32).hex(),
        VALORA_ENV=environment,
        DEBUG=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        HTTPS_ONLY=https_only,
        ALLOWED_HOSTS=allowed_hosts,
        TRUSTED_PROXY_COUNT=trusted_proxy_count,
        BACKUP_DIR=os.getenv("BACKUP_DIR", os.path.join(app.instance_path, "backups")),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", default_database),
        FRONTEND_DIST_DIR=os.getenv("FRONTEND_DIST_DIR", ""),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_AS_ASCII=False,
        FRONTEND_BASE_URL=os.getenv("FRONTEND_BASE_URL", "http://localhost:5173"),
        SESSION_COOKIE_NAME="valora_session",
        SESSION_COOKIE_SECURE=secure_cookie,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_IDLE_TIMEOUT_SECONDS=1800,
        LOGIN_FAILURE_LIMIT=5,
        LOGIN_FAILURE_WINDOW_SECONDS=900,
        LOGIN_LOCK_SECONDS=900,
        MAX_CONTENT_LENGTH=64 * 1024,
    )

    if test_config:
        app.config.update(test_config)

    if app.config["TRUSTED_PROXY_COUNT"] < 0:
        raise ValueError("TRUSTED_PROXY_COUNT deve ser um inteiro não negativo.")
    if app.config["VALORA_ENV"] == "production":
        if not secret_key or len(secret_key) < 32:
            raise ValueError("Configure SECRET_KEY com pelo menos 32 caracteres em produção.")
        if not app.config["SESSION_COOKIE_SECURE"] or not app.config["HTTPS_ONLY"]:
            raise ValueError("Produção exige HTTPS_ONLY e SESSION_COOKIE_SECURE habilitados.")
        if not app.config["ALLOWED_HOSTS"]:
            raise ValueError("Configure ALLOWED_HOSTS com os domínios públicos em produção.")
        if any(not origin.lower().startswith("https://") for origin in cors_origins):
            raise ValueError("CORS_ORIGINS deve usar HTTPS em produção.")
        if app.config["DEBUG"]:
            raise ValueError("FLASK_DEBUG não pode ser habilitado em produção.")

    database_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if not database_uri.startswith("sqlite:"):
        raise ValueError("O Valora exige uma URL de banco SQLite.")
    static_root = Path(app.static_folder).resolve()
    frontend_dist = (
        Path(app.config["FRONTEND_DIST_DIR"]).resolve()
        if app.config["FRONTEND_DIST_DIR"]
        else None
    )
    backup_path = Path(app.config["BACKUP_DIR"]).resolve()
    public_roots = [static_root]
    if frontend_dist:
        if not (frontend_dist / "index.html").is_file():
            raise ValueError("FRONTEND_DIST_DIR deve conter o index.html compilado.")
        public_roots.append(frontend_dist)
    if any(backup_path == root or root in backup_path.parents for root in public_roots):
        raise ValueError("BACKUP_DIR deve ficar fora das pastas públicas de arquivos estáticos.")

    CORS(
        app,
        origins=cors_origins,
        supports_credentials=True,
        allow_headers=["Content-Type", "X-CSRF-Token", "Idempotency-Key"],
    )
    db.init_app(app)
    if app.config["TRUSTED_PROXY_COUNT"]:
        app.wsgi_app = ProxyFix(
            app.wsgi_app,
            x_proto=app.config["TRUSTED_PROXY_COUNT"],
        )

    from app.api import api_bp
    from app.auth import auth_bp
    from app.auth.mailer import SimulatedEmailSender
    from app.auth.security import install_auth_middleware
    from app.auth.service import AuthError
    from app.backup import register_backup_commands
    from app.cards import cards_bp
    from app.configuration import configuration_bp
    from app.debts import debts_bp
    from app.dashboard import dashboard_bp
    from app.expenses import expenses_bp
    from app.goals import goals_bp
    from app.incomes import incomes_bp
    from app.investments import investments_bp
    from app.repositories.financial import RepositoryError

    app.config.setdefault("EMAIL_SENDER", SimulatedEmailSender())
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(cards_bp)
    app.register_blueprint(configuration_bp)
    app.register_blueprint(debts_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(incomes_bp)
    app.register_blueprint(investments_bp)
    install_auth_middleware(app)
    from app.idempotency import install_idempotency_middleware

    install_idempotency_middleware(app)
    register_backup_commands(app)

    with app.app_context():
        engine = db.engine
        database_path = engine.url.database
        if database_path and database_path != ":memory:":
            resolved_database_path = Path(database_path)
            if not resolved_database_path.is_absolute():
                resolved_database_path = Path(app.instance_path) / resolved_database_path
            resolved_database_path = resolved_database_path.resolve()
            if any(
                resolved_database_path == root or root in resolved_database_path.parents
                for root in public_roots
            ):
                raise ValueError(
                    "O banco SQLite deve ficar fora da pasta pública de arquivos estáticos."
                )

        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
            if os.name != "nt":
                database_path = engine.url.database
                if database_path and database_path != ":memory:":
                    path = Path(database_path)
                    if not path.is_absolute():
                        path = Path(app.instance_path) / path
                    if path.is_file():
                        path.chmod(0o600)

        @app.cli.command("db-upgrade")
        def db_upgrade():
            from app.migrations import upgrade_database

            migration_dir = os.path.join(
                os.path.dirname(app.root_path), "migrations", "versions"
            )
            applied = upgrade_database(engine, migration_dir)
            print(f"Migrações aplicadas: {', '.join(applied) or 'nenhuma'}")

        if frontend_dist:
            @app.get("/")
            def frontend_index():
                return send_from_directory(frontend_dist, "index.html")

            @app.get("/dashboard")
            @app.get("/financeiro")
            @app.get("/financeiro/receitas")
            @app.get("/receitas")
            @app.get("/financeiro/despesas")
            @app.get("/despesas")
            @app.get("/cartoes")
            @app.get("/investimentos")
            @app.get("/dividas")
            @app.get("/metas")
            @app.get("/configuracoes")
            def frontend_page():
                return send_from_directory(frontend_dist, "index.html")

            @app.get("/assets/<path:filename>")
            def frontend_asset(filename):
                return send_from_directory(frontend_dist / "assets", filename)

    @app.errorhandler(RepositoryError)
    def handle_repository_error(error):
        return {"error": error.message}, error.status_code

    @app.errorhandler(AuthError)
    def handle_auth_error(error):
        body = {"error": error.message}
        if error.field:
            body["field"] = error.field
        if error.retry_after is not None:
            body["retry_after"] = error.retry_after
        return jsonify(body), error.status_code

    return app
