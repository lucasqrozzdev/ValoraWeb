import hashlib
import re
import sqlite3
from pathlib import Path

from sqlalchemy import text


_MIGRATION_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class MigrationError(RuntimeError):
    pass


def _migration_files(migration_dir):
    directory = Path(migration_dir)
    files = []
    for path in directory.iterdir():
        match = _MIGRATION_NAME.fullmatch(path.name)
        if match and path.is_file():
            files.append((match.group(1), path))
    return sorted(files, key=lambda item: item[0])


def _execute_script(connection, script):
    pending = ""
    for line in script.splitlines():
        pending += line + "\n"
        if sqlite3.complete_statement(pending):
            statement = pending.strip()
            if statement:
                connection.exec_driver_sql(statement)
            pending = ""
    if pending.strip():
        raise MigrationError("A migração contém uma instrução SQL incompleta.")


def upgrade_database(engine, migration_dir):
    files = _migration_files(migration_dir)
    versions = [version for version, _ in files]
    if len(versions) != len(set(versions)):
        raise MigrationError("Há versões de migração duplicadas.")

    applied_now = []
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                checksum TEXT NOT NULL,
                applied_at TEXT NOT NULL DEFAULT
                    (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
            """
        )
        applied = {
            row["version"]: row["checksum"]
            for row in connection.execute(
                text("SELECT version, checksum FROM schema_migrations")
            ).mappings()
        }

        known_versions = set(versions)
        if set(applied) - known_versions:
            raise MigrationError(
                "O banco contém uma versão aplicada sem arquivo de migração."
            )

        for version, path in files:
            contents = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(contents.encode("utf-8")).hexdigest()
            if version in applied:
                if applied[version] != checksum:
                    raise MigrationError(
                        f"A migração aplicada {path.name} foi modificada."
                    )
                continue

            _execute_script(connection, contents)
            connection.execute(
                text(
                    "INSERT INTO schema_migrations (version, checksum) "
                    "VALUES (:version, :checksum)"
                ),
                {"version": version, "checksum": checksum},
            )
            applied_now.append(version)

        violations = connection.exec_driver_sql(
            "PRAGMA foreign_key_check"
        ).fetchall()
        if violations:
            raise MigrationError(
                f"A migração deixou violações de chave estrangeira: {violations}"
            )

    return applied_now
