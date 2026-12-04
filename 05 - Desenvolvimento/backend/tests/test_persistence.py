from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import create_app, db
from app.migrations import MigrationError, upgrade_database
from app.repositories import RecordNotFound, RepositoryValidationError


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_DIR = BACKEND_DIR / "migrations" / "versions"


def _account(repository, user_id, name="Conta principal"):
    return repository.create(
        "accounts",
        user_id,
        {
            "name": name,
            "kind": "account",
            "opening_balance_cents": 12500,
        },
    )


def _category(repository, user_id, name="Salário"):
    return repository.create(
        "categories",
        user_id,
        {"name": name, "nature": "income"},
    )


def _income_origin(repository, user_id):
    return repository.create("income_origins", user_id, {"name": "Emprego"})


def _payment_method(repository, user_id, name="Pix", is_credit_card=False):
    return repository.create(
        "payment_methods",
        user_id,
        {"name": name, "is_credit_card": is_credit_card},
    )


def test_clean_database_migrates_and_foreign_keys_are_enabled(app):
    with app.app_context():
        with db.engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
            assert connection.exec_driver_sql(
                "SELECT version FROM schema_migrations ORDER BY version"
            ).scalars().all() == [
                "0001", "0002", "0003", "0004", "0005", "0006", "0007", "0008",
                "0009", "0010",
            ]
            assert connection.exec_driver_sql(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name IN "
                "('users', 'accounts', 'categories', 'subcategories', "
                "'income_origins', 'payment_methods', 'investment_types', "
                "'institutions', 'recurrences', 'incomes', 'expenses', "
                "'cards', 'purchases', 'purchase_installments', 'invoices', "
                "'invoice_payments', 'investments', 'investment_movements', "
                "'debts', 'debt_installments', 'audit_events', "
                "'account_transfers', 'card_parameter_history', "
                "'idempotency_requests', 'security_events', 'financial_goals')"
            ).scalar_one() == 26
        assert upgrade_database(db.engine, MIGRATION_DIR) == []


def test_versioned_migration_command_supports_clean_install():
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        }
    )
    result = application.test_cli_runner().invoke(args=["db-upgrade"])
    assert result.exit_code == 0, result.output
    assert "0001" in result.output
    with application.app_context():
        assert db.engine.connect().exec_driver_sql(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).scalars().all() == [
            "0001", "0002", "0003", "0004", "0005", "0006", "0007", "0008",
            "0009", "0010",
        ]
        db.engine.dispose()


def test_migration_checksum_prevents_editing_an_applied_version(tmp_path, app):
    with app.app_context():
        migration = tmp_path / "versions"
        migration.mkdir()
        source = MIGRATION_DIR / "0001_initial.sql"
        (migration / source.name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        connection_app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
            }
        )
        with connection_app.app_context():
            upgrade_database(db.engine, migration)
            changed_script = source.read_text(encoding="utf-8") + "\n-- changed\n"
            (migration / source.name).write_text(changed_script, encoding="utf-8")
            with pytest.raises(MigrationError, match="foi modificada"):
                upgrade_database(db.engine, migration)
            db.engine.dispose()


def test_cent_values_are_integers_and_positive(repository, user_ids, app):
    owner_id, _ = user_ids
    category = _category(repository, owner_id)
    origin = _income_origin(repository, owner_id)
    account = _account(repository, owner_id)
    with pytest.raises(RepositoryValidationError, match="inteiro em centavos"):
        repository.create(
            "incomes",
            owner_id,
            {
                "description": "Salário",
                "amount_cents": 10.25,
                "expected_date": "2026-11-01",
                "competence": "2026-11",
                "category_id": category["id"],
                "origin_id": origin["id"],
                "account_id": account["id"],
                "status": "pending",
            },
        )

    account = _account(repository, owner_id, "Conta válida")
    with app.app_context(), pytest.raises(IntegrityError):
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO accounts "
                    "(user_id, name, kind, opening_balance_cents) "
                    "VALUES (:user_id, 'Negativa', 'account', -1)"
                ),
                {"user_id": owner_id},
            )
    assert account["opening_balance_cents"] == 12500


def test_foreign_keys_reject_cross_user_references(repository, user_ids):
    owner_id, other_user_id = user_ids
    owner_account = _account(repository, owner_id)
    owner_category = _category(repository, owner_id)
    owner_origin = _income_origin(repository, owner_id)
    other_account = _account(repository, other_user_id, "Conta do Bruno")

    with pytest.raises(RepositoryValidationError, match="integridade"):
        repository.create(
            "incomes",
            other_user_id,
            {
                "description": "Receita indevida",
                "amount_cents": 1000,
                "expected_date": "2026-11-01",
                "competence": "2026-11",
                "category_id": owner_category["id"],
                "origin_id": owner_origin["id"],
                "account_id": other_account["id"],
                "status": "pending",
            },
        )

    assert repository.get("accounts", owner_id, owner_account["id"])["id"] == owner_account["id"]
    with pytest.raises(RecordNotFound):
        repository.get("accounts", other_user_id, owner_account["id"])


def test_subcategory_must_match_parent_category(repository, user_ids):
    owner_id, _ = user_ids
    account = _account(repository, owner_id)
    expense_category = repository.create(
        "categories",
        owner_id,
        {"name": "Moradia", "nature": "expense"},
    )
    other_expense_category = repository.create(
        "categories",
        owner_id,
        {"name": "Transporte", "nature": "expense"},
    )
    subcategory = repository.create(
        "subcategories",
        owner_id,
        {"category_id": other_expense_category["id"], "name": "Combustível"},
    )
    payment_method = _payment_method(repository, owner_id)

    with pytest.raises(RepositoryValidationError, match="integridade"):
        repository.create(
            "expenses",
            owner_id,
            {
                "description": "Lançamento inconsistente",
                "amount_cents": 1000,
                "transaction_date": "2026-11-01",
                "due_date": "2026-11-05",
                "competence": "2026-11",
                "category_id": expense_category["id"],
                "subcategory_id": subcategory["id"],
                "expense_type": "fixed",
                "payment_method_id": payment_method["id"],
                "account_id": account["id"],
                "status": "pending",
                "origin": "manual",
            },
        )


def test_manual_expense_cannot_use_credit_card_payment(repository, user_ids):
    owner_id, _ = user_ids
    category = repository.create(
        "categories",
        owner_id,
        {"name": "Moradia", "nature": "expense"},
    )
    account = _account(repository, owner_id)
    credit_card = _payment_method(
        repository, owner_id, "Cartão de crédito", is_credit_card=True
    )

    with pytest.raises(RepositoryValidationError, match="integridade"):
        repository.create(
            "expenses",
            owner_id,
            {
                "description": "Compra manual no cartão",
                "amount_cents": 1500,
                "transaction_date": "2026-11-01",
                "due_date": "2026-11-05",
                "competence": "2026-11",
                "category_id": category["id"],
                "expense_type": "variable",
                "payment_method_id": credit_card["id"],
                "account_id": account["id"],
                "status": "pending",
                "origin": "manual",
            },
        )


def test_edits_and_soft_deletes_are_audited_and_hidden(repository, user_ids, app):
    owner_id, other_user_id = user_ids
    account = _account(repository, owner_id)
    category = _category(repository, owner_id)
    origin = _income_origin(repository, owner_id)
    income = repository.create(
        "incomes",
        owner_id,
        {
            "description": "Salário",
            "amount_cents": 500000,
            "expected_date": "2026-11-05",
            "competence": "2026-11",
            "category_id": category["id"],
            "origin_id": origin["id"],
            "account_id": account["id"],
            "status": "pending",
        },
    )

    changed = repository.update(
        "incomes",
        owner_id,
        income["id"],
        {"description": "Salário mensal"},
    )
    assert changed["description"] == "Salário mensal"
    with pytest.raises(RecordNotFound):
        repository.update(
            "incomes", other_user_id, income["id"], {"description": "Acesso alheio"}
        )

    deleted = repository.soft_delete("incomes", owner_id, income["id"])
    assert deleted["deleted_at"]
    assert repository.list("incomes", owner_id) == []
    assert repository.list("incomes", owner_id, include_deleted=True)[0]["id"] == income["id"]
    with pytest.raises(RecordNotFound):
        repository.get("incomes", owner_id, income["id"])

    with app.app_context():
        with db.engine.connect() as connection:
            events = connection.execute(
                text(
                    "SELECT action FROM audit_events "
                    "WHERE user_id = :user_id AND entity_type = 'incomes' "
                    "AND entity_id = :entity_id ORDER BY id"
                ),
                {"user_id": owner_id, "entity_id": income["id"]},
            ).scalars().all()
            snapshots = connection.execute(
                text(
                    "SELECT before_json, after_json FROM audit_events "
                    "WHERE user_id = :user_id AND entity_type = 'incomes' "
                    "AND entity_id = :entity_id AND action = 'update'"
                ),
                {"user_id": owner_id, "entity_id": income["id"]},
            ).one()
    assert events == ["create", "update", "soft_delete"]
    assert "Salário" in snapshots.before_json
    assert "Salário mensal" in snapshots.after_json


def test_deactivation_preserves_account_and_audits_it(repository, user_ids, app):
    owner_id, _ = user_ids
    account = _account(repository, owner_id)
    result = repository.soft_delete("accounts", owner_id, account["id"])
    assert result["active"] == 0
    assert repository.list("accounts", owner_id) == []
    assert repository.list("accounts", owner_id, include_inactive=True)[0]["id"] == account["id"]
    with app.app_context():
        with db.engine.connect() as connection:
            count = connection.execute(
                text(
                    "SELECT COUNT(*) FROM accounts "
                    "WHERE id = :id AND user_id = :user_id"
                ),
                {"id": account["id"], "user_id": owner_id},
            ).scalar_one()
    assert count == 1


def test_database_constraints_reject_non_iso_dates(repository, user_ids):
    owner_id, _ = user_ids
    with pytest.raises(RepositoryValidationError, match="data ISO válida"):
        repository.create(
            "accounts",
            owner_id,
            {
                "name": "Conta inválida",
                "kind": "account",
                "opening_balance_date": "2026-02-30",
            },
        )
