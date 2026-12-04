import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click

from app import db


_BACKUP_NAME = re.compile(r"^valora-(\d{4}-\d{2}-\d{2})\.sqlite3$")
_TEMP_BACKUP_NAME = re.compile(
    r"^\.valora-\d{4}-\d{2}-\d{2}\.sqlite3\.[a-f0-9]{32}\.tmp$"
)


class BackupError(RuntimeError):
    pass


def _ensure_private_directory(path):
    path.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        path.chmod(0o700)


def _set_private_file_mode(path):
    if os.name != "nt":
        path.chmod(0o600)


@contextmanager
def _backup_lock(directory):
    lock_path = Path(directory) / ".backup.lock"
    handle = lock_path.open("a+b")
    _set_private_file_mode(lock_path)
    locked = False
    try:
        if os.name == "nt":
            import msvcrt

            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        locked = True
        yield
    finally:
        try:
            if locked and os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            elif locked:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def _verify_database(connection):
    result = connection.execute("PRAGMA integrity_check").fetchone()
    if result is None or result[0] != "ok":
        raise BackupError("O arquivo SQLite falhou na verificação de integridade.")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise BackupError("O arquivo SQLite contém referências inconsistentes.")


def prune_backups(backup_dir, *, now=None, keep=None):
    directory = Path(backup_dir)
    if not directory.exists():
        return []
    now = now or datetime.now(timezone.utc)
    cutoff = (now.date() - timedelta(days=29)).isoformat()
    removed = []
    for path in directory.iterdir():
        match = _BACKUP_NAME.fullmatch(path.name)
        if not match or path == keep or match.group(1) >= cutoff:
            continue
        path.unlink()
        removed.append(path)
    return removed


def purge_backups(backup_dir):
    directory = Path(backup_dir)
    if not directory.exists():
        return []
    removed = []
    with _backup_lock(directory):
        for path in directory.iterdir():
            if _BACKUP_NAME.fullmatch(path.name) or _TEMP_BACKUP_NAME.fullmatch(path.name):
                path.unlink()
                removed.append(path)
    return removed


def create_backup(engine, backup_dir, *, now=None):
    now = now or datetime.now(timezone.utc)
    directory = Path(backup_dir)
    _ensure_private_directory(directory)
    target = directory / f"valora-{now.date().isoformat()}.sqlite3"
    temporary = directory / f".{target.name}.{uuid.uuid4().hex}.tmp"
    with _backup_lock(directory):
        source = engine.raw_connection()
        destination = None
        try:
            source_connection = source.driver_connection
            destination = sqlite3.connect(str(temporary))
            source_connection.backup(destination)
            _verify_database(destination)
            destination.close()
            destination = None
            _set_private_file_mode(temporary)
            os.replace(temporary, target)
            _set_private_file_mode(target)
            prune_backups(directory, now=now, keep=target)
            return target
        except Exception as error:
            if isinstance(error, BackupError):
                raise
            raise BackupError("Não foi possível criar o backup SQLite.") from error
        finally:
            if destination is not None:
                destination.close()
            source.close()
            if temporary.exists():
                temporary.unlink()


def _validate_backup(backup_path):
    path = Path(backup_path)
    if not path.is_file():
        raise BackupError("O arquivo de backup não foi encontrado.")
    try:
        connection = sqlite3.connect(str(path))
        try:
            _verify_database(connection)
            has_migrations = connection.execute(
                """
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'schema_migrations'
                """
            ).fetchone()
            if has_migrations is None:
                raise BackupError("O arquivo não contém um banco Valora válido.")
        finally:
            connection.close()
    except sqlite3.DatabaseError as error:
        raise BackupError("O arquivo de backup não é um SQLite válido.") from error
    return path


def restore_backup(backup_path, database_path):
    source_path = _validate_backup(backup_path)
    target_path = Path(database_path)
    if source_path.resolve() == target_path.resolve():
        raise BackupError("O backup e o banco de destino devem ser arquivos diferentes.")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = target_path.with_name(f".{target_path.name}.{uuid.uuid4().hex}.restore")
    source = sqlite3.connect(str(source_path))
    destination = None
    try:
        destination = sqlite3.connect(str(temporary))
        source.backup(destination)
        _verify_database(destination)
        destination.close()
        destination = None
        _set_private_file_mode(temporary)
        os.replace(temporary, target_path)
        _set_private_file_mode(target_path)
        return target_path
    except Exception as error:
        if isinstance(error, BackupError):
            raise
        raise BackupError("Não foi possível restaurar o banco SQLite.") from error
    finally:
        source.close()
        if destination is not None:
            destination.close()
        if temporary.exists():
            temporary.unlink()


def database_file(engine, instance_path):
    database = engine.url.database
    if not database or database == ":memory:":
        raise BackupError("Backup e restauração exigem um arquivo SQLite persistente.")
    path = Path(database)
    return path if path.is_absolute() else Path(instance_path) / path


def register_backup_commands(app):
    @app.cli.command("db-backup")
    def db_backup_command():
        target = create_backup(db.engine, app.config["BACKUP_DIR"])
        click.echo(f"Backup SQLite criado: {target.name}")

    @app.cli.command("db-restore")
    @click.option("--from", "backup_path", required=True, type=click.Path(exists=True))
    def db_restore_command(backup_path):
        target = database_file(db.engine, app.instance_path)
        restore_backup(backup_path, target)
        click.echo("Banco SQLite restaurado. Reinicie a aplicação.")
