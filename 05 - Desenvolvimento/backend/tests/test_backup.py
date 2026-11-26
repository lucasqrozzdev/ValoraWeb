import sqlite3
from datetime import datetime, timezone

import pytest
from sqlalchemy import text

from app import db
from app.backup import BackupError, create_backup, prune_backups, restore_backup


def test_backup_restores_a_consistent_sqlite_database(app, user_ids, tmp_path):
    owner_id, _ = user_ids
    with app.app_context():
        backup_path = create_backup(
            db.engine,
            tmp_path / "backups",
            now=datetime(2026, 11, 25, 12, tzinfo=timezone.utc),
        )
        with db.engine.begin() as connection:
            connection.execute(
                text("UPDATE users SET name = 'Alterado' WHERE id = :user_id"),
                {"user_id": owner_id},
            )

    restored_path = restore_backup(backup_path, tmp_path / "restored.sqlite3")
    with sqlite3.connect(restored_path) as connection:
        assert connection.execute(
            "SELECT name FROM users WHERE id = ?", (owner_id,)
        ).fetchone() == ("Ana",)
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("PRAGMA foreign_key_check").fetchone() is None


def test_backup_retention_keeps_the_latest_30_calendar_days(tmp_path):
    older = tmp_path / "valora-2026-10-26.sqlite3"
    oldest_kept = tmp_path / "valora-2026-10-27.sqlite3"
    unrelated = tmp_path / "other.sqlite3"
    for path in (older, oldest_kept, unrelated):
        path.write_text("test", encoding="utf-8")

    removed = prune_backups(
        tmp_path, now=datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
    )

    assert removed == [older]
    assert not older.exists()
    assert oldest_kept.exists()
    assert unrelated.exists()


def test_restore_rejects_a_corrupt_backup(tmp_path):
    corrupt = tmp_path / "corrupt.sqlite3"
    corrupt.write_bytes(b"not sqlite")

    with pytest.raises(BackupError, match="SQLite válido"):
        restore_backup(corrupt, tmp_path / "destination.sqlite3")
