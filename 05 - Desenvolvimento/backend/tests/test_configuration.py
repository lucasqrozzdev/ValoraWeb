from sqlalchemy import text
import importlib
from datetime import datetime, timezone

from app import db


def register(client, email="ana@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Ana Silva",
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"], response.json["csrf_token"]


def create_account(client, csrf_token, name, balance_cents, opening_date="2019-01-01"):
    response = client.post(
        "/api/configuration/accounts",
        json={
            "name": name,
            "kind": "account",
            "institution": "Banco de teste",
            "opening_balance_cents": balance_cents,
            "opening_balance_date": opening_date,
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 201, response.json
    return response.json


def api_call(client, method, path, csrf_token, **kwargs):
    return getattr(client, method)(
        path,
        headers={"X-CSRF-Token": csrf_token},
        **kwargs,
    )


def test_registration_seeds_editable_user_scoped_catalogs(app, client):
    first_user, _ = register(client)
    second_client = client.application.test_client()
    second_user, _ = register(second_client, "bia@example.com")

    with app.app_context():
        with db.engine.connect() as connection:
            counts = connection.execute(
                text(
                    """
                    SELECT user_id, entity_type, COUNT(*) AS count
                    FROM audit_events
                    WHERE user_id IN (:first, :second)
                      AND entity_type IN (
                          'categories', 'subcategories', 'income_origins',
                          'payment_methods', 'investment_types'
                      )
                    GROUP BY user_id, entity_type
                    """
                ),
                {"first": first_user, "second": second_user},
            ).mappings().all()
    assert {row["entity_type"]: row["count"] for row in counts if row["user_id"] == first_user} == {
        "categories": 12,
        "income_origins": 4,
        "investment_types": 4,
        "payment_methods": 4,
        "subcategories": 10,
    }

    first_configuration = client.get("/api/configuration").json
    second_configuration = second_client.get("/api/configuration").json
    assert [
        (item["name"], item["nature"])
        for item in first_configuration["categories"]
    ] == [
        (item["name"], item["nature"])
        for item in second_configuration["categories"]
    ]
    assert first_configuration["preferences"]["currency"] == "BRL"
    assert first_configuration["preferences"]["date_format"] == "DD/MM/YYYY"

    csrf_token = client.get("/api/auth/session").json["csrf_token"]
    response = api_call(
        client,
        "patch",
        f"/api/configuration/categories/{first_configuration['categories'][0]['id']}",
        csrf_token,
        json={"name": "Nome personalizado"},
    )
    assert response.status_code == 200
    assert client.get("/api/configuration").json["categories"][0]["name"] == "Nome personalizado"
    assert second_client.get("/api/configuration").json["categories"][0]["name"] != "Nome personalizado"


def test_configuration_requires_auth_and_rejects_duplicate_catalog_names(client):
    assert client.get("/api/configuration").status_code == 401
    _, csrf_token = register(client)
    no_csrf = client.post(
        "/api/configuration/categories",
        json={"name": "Transporte", "nature": "expense"},
    )
    assert no_csrf.status_code == 403

    created = api_call(
        client,
        "post",
        "/api/configuration/categories",
        csrf_token,
        json={"name": "Transporte", "nature": "expense"},
    )
    assert created.status_code == 201
    duplicate = api_call(
        client,
        "post",
        "/api/configuration/categories",
        csrf_token,
        json={"name": "transporte", "nature": "expense"},
    )
    assert duplicate.status_code == 400

    same_name_other_nature = api_call(
        client,
        "post",
        "/api/configuration/categories",
        csrf_token,
        json={"name": "Transporte", "nature": "income"},
    )
    assert same_name_other_nature.status_code == 201

    origin = api_call(
        client,
        "post",
        "/api/configuration/income_origins",
        csrf_token,
        json={"name": "Consultoria"},
    )
    assert origin.status_code == 201
    duplicate_origin = api_call(
        client,
        "post",
        "/api/configuration/income_origins",
        csrf_token,
        json={"name": "consultoria"},
    )
    assert duplicate_origin.status_code == 400


def test_account_creation_requires_a_valid_account_kind(client):
    _, csrf_token = register(client)
    payload = {
        "name": "Conta sem tipo",
        "opening_balance_cents": 0,
        "opening_balance_date": "2026-01-15",
    }

    missing_kind = api_call(
        client,
        "post",
        "/api/configuration/accounts",
        csrf_token,
        json=payload,
    )
    invalid_kind = api_call(
        client,
        "post",
        "/api/configuration/accounts",
        csrf_token,
        json={**payload, "kind": "checking"},
    )

    assert missing_kind.status_code == 400
    assert missing_kind.json["error"] == "Selecione um tipo de conta válido."
    assert invalid_kind.status_code == 400
    assert invalid_kind.json["error"] == "Selecione um tipo de conta válido."


def test_account_transfer_preserves_consolidated_balance_and_is_not_income_or_expense(
    app, client
):
    _, csrf_token = register(client)
    source = create_account(client, csrf_token, "Conta origem", 10000)
    destination = create_account(client, csrf_token, "Conta destino", 2500)

    response = api_call(
        client,
        "post",
        "/api/configuration/transfers",
        csrf_token,
        json={
            "source_account_id": source["id"],
            "destination_account_id": destination["id"],
            "amount_cents": 1500,
            "transfer_date": "2020-02-01",
        },
    )
    assert response.status_code == 201
    assert response.json["amount_cents"] == 1500

    configuration = client.get("/api/configuration").json
    accounts = {account["id"]: account for account in configuration["accounts"]}
    assert accounts[source["id"]]["current_balance_cents"] == 8500
    assert accounts[destination["id"]]["current_balance_cents"] == 4000
    assert configuration["total_balance_cents"] == 12500
    with app.app_context():
        with db.engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM incomes")).scalar_one() == 0
            assert connection.execute(text("SELECT COUNT(*) FROM expenses")).scalar_one() == 0

    linked_delete = api_call(
        client,
        "delete",
        f"/api/configuration/accounts/{source['id']}",
        csrf_token,
    )
    assert linked_delete.status_code == 409
    assert linked_delete.json["can_deactivate"] is True
    deactivated = api_call(
        client,
        "post",
        f"/api/configuration/accounts/{source['id']}/deactivate",
        csrf_token,
        json={},
    )
    assert deactivated.json["active"] == 0


def test_transfer_rejects_same_account_and_dates_before_opening(client):
    _, csrf_token = register(client)
    source = create_account(client, csrf_token, "Conta origem", 10000, "2022-01-01")
    destination = create_account(client, csrf_token, "Conta destino", 10000, "2022-01-01")

    same_account = api_call(
        client,
        "post",
        "/api/configuration/transfers",
        csrf_token,
        json={
            "source_account_id": source["id"],
            "destination_account_id": source["id"],
            "amount_cents": 100,
            "transfer_date": "2022-02-01",
        },
    )
    assert same_account.status_code == 400

    before_opening = api_call(
        client,
        "post",
        "/api/configuration/transfers",
        csrf_token,
        json={
            "source_account_id": source["id"],
            "destination_account_id": destination["id"],
            "amount_cents": 100,
            "transfer_date": "2021-12-31",
        },
    )
    assert before_opening.status_code == 400
    assert "anteceder" in before_opening.json["error"]

    oversized = api_call(
        client,
        "post",
        "/api/configuration/transfers",
        csrf_token,
        json={
            "source_account_id": source["id"],
            "destination_account_id": destination["id"],
            "amount_cents": 100_000_000_000,
            "transfer_date": "2022-02-01",
        },
    )
    assert oversized.status_code == 400
    assert "999.999.999,99" in oversized.json["error"]


def test_account_opening_balance_rejects_amount_over_limit(client):
    _, csrf_token = register(client)
    response = client.post(
        "/api/configuration/accounts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Saldo inválido",
            "kind": "account",
            "opening_balance_cents": 100_000_000_000,
            "opening_balance_date": "2026-01-01",
        },
    )
    assert response.status_code == 400
    assert "999.999.999,99" in response.json["error"]


def test_account_balance_obeys_opening_date_and_counts_only_effective_cash_flows(
    app, client, repository
):
    user_id, csrf_token = register(client)
    account = create_account(client, csrf_token, "Conta saldo", 10000, "2019-01-01")
    categories = repository.list("categories", user_id)
    origins = repository.list("income_origins", user_id)
    payment_methods = repository.list("payment_methods", user_id)
    category_income = next(
        item for item in categories if item["name"] == "Salário"
    )
    category_expense = next(
        item for item in categories if item["name"] == "Moradia"
    )
    origin = next(item for item in origins if item["name"] == "Emprego")
    pix = next(item for item in payment_methods if item["name"] == "Pix")

    for name, amount, received_date in (
        ("Antes do saldo inicial", 5000, "2018-12-31"),
        ("Receita recebida", 3000, "2020-01-01"),
    ):
        repository.create(
            "incomes",
            user_id,
            {
                "description": name,
                "amount_cents": amount,
                "expected_date": received_date,
                "received_date": received_date,
                "competence": received_date[:7],
                "category_id": category_income["id"],
                "origin_id": origin["id"],
                "account_id": account["id"],
                "status": "received",
            },
        )
    for name, amount, method, origin_value in (
        ("Despesa manual paga", 1000, pix, "manual"),
    ):
        repository.create(
            "expenses",
            user_id,
            {
                "description": name,
                "amount_cents": amount,
                "transaction_date": "2020-02-01",
                "due_date": "2020-02-01",
                "paid_date": "2020-02-01",
                "competence": "2020-02",
                "category_id": category_expense["id"],
                "expense_type": "fixed",
                "payment_method_id": method["id"],
                "account_id": account["id"],
                "status": "paid",
                "origin": origin_value,
            },
        )

    configuration = client.get("/api/configuration").json
    updated = next(item for item in configuration["accounts"] if item["id"] == account["id"])
    assert updated["current_balance_cents"] == 12000


def test_linked_category_is_offered_for_deactivation_and_history_is_preserved(
    app, client, repository
):
    user_id, csrf_token = register(client)
    account = create_account(client, csrf_token, "Conta da categoria", 10000)
    category = next(
        item
        for item in repository.list("categories", user_id)
        if item["name"] == "Moradia"
    )
    payment_method = next(
        item
        for item in repository.list("payment_methods", user_id)
        if item["name"] == "Pix"
    )
    expense = repository.create(
        "expenses",
        user_id,
        {
            "description": "Aluguel histórico",
            "amount_cents": 1000,
            "transaction_date": "2020-01-01",
            "due_date": "2020-01-05",
            "competence": "2020-01",
            "category_id": category["id"],
            "expense_type": "fixed",
            "payment_method_id": payment_method["id"],
            "account_id": account["id"],
            "status": "pending",
            "origin": "manual",
        },
    )

    blocked = api_call(
        client,
        "delete",
        f"/api/configuration/categories/{category['id']}",
        csrf_token,
    )
    assert blocked.status_code == 409
    assert blocked.json["can_deactivate"] is True
    deactivated = api_call(
        client,
        "post",
        f"/api/configuration/categories/{category['id']}/deactivate",
        csrf_token,
        json={},
    )
    assert deactivated.json["active"] == 0
    assert repository.get("expenses", user_id, expense["id"])["category_id"] == category["id"]
    assert category["id"] not in {
        item["id"] for item in client.get("/api/configuration").json["categories"]
    }
    all_categories = client.get(
        "/api/configuration?include_inactive=true"
    ).json["categories"]
    assert next(item for item in all_categories if item["id"] == category["id"])["active"] == 0
    assert category["id"] not in {
        item["category_id"]
        for item in client.get("/api/configuration").json["subcategories"]
    }


def test_linked_card_is_offered_for_deactivation(client, repository):
    user_id, csrf_token = register(client)
    card = repository.create(
        "cards",
        user_id,
        {
            "name": "Cartão histórico",
            "institution": "Banco de teste",
            "credit_limit_cents": 100000,
            "closing_day": 25,
            "due_day": 5,
        },
    )
    invoice = repository.create(
        "invoices",
        user_id,
        {
            "card_id": card["id"],
            "competence": "2020-01",
            "closing_date": "2020-01-25",
            "due_date": "2020-02-05",
            "total_amount_cents": 1000,
            "status": "open",
        },
    )

    blocked = api_call(
        client,
        "delete",
        f"/api/configuration/cards/{card['id']}",
        csrf_token,
    )
    assert blocked.status_code == 409
    deactivated = api_call(
        client,
        "post",
        f"/api/configuration/cards/{card['id']}/deactivate",
        csrf_token,
        json={},
    )
    assert deactivated.json["active"] == 0
    assert repository.get("invoices", user_id, invoice["id"])["card_id"] == card["id"]


def test_unlinked_records_are_deleted_and_invalid_timezone_is_rejected(client):
    _, csrf_token = register(client)
    category = api_call(
        client,
        "post",
        "/api/configuration/categories",
        csrf_token,
        json={"name": "Temporária", "nature": "expense"},
    )
    deleted = api_call(
        client,
        "delete",
        f"/api/configuration/categories/{category.json['id']}",
        csrf_token,
    )
    assert deleted.status_code == 200

    invalid_timezone = api_call(
        client,
        "patch",
        "/api/configuration/preferences",
        csrf_token,
        json={"timezone": "Mars/Olympus"},
    )
    assert invalid_timezone.status_code == 400

    saved_timezone = api_call(
        client,
        "patch",
        "/api/configuration/preferences",
        csrf_token,
        json={"timezone": "UTC"},
    )
    assert saved_timezone.status_code == 200
    assert saved_timezone.json["timezone"] == "UTC"
    assert saved_timezone.json["currency"] == "BRL"
    assert saved_timezone.json["date_format"] == "DD/MM/YYYY"


def test_timezone_change_updates_local_current_date(client, monkeypatch):
    _, csrf_token = register(client)

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            fixed_utc = datetime(2026, 1, 1, 0, 30, tzinfo=timezone.utc)
            return fixed_utc.astimezone(tz) if tz else fixed_utc.replace(tzinfo=None)

    service_module = importlib.import_module("app.configuration.service")
    monkeypatch.setattr(service_module, "datetime", FixedClock)
    utc = api_call(
        client,
        "patch",
        "/api/configuration/preferences",
        csrf_token,
        json={"timezone": "UTC"},
    )
    pacific = api_call(
        client,
        "patch",
        "/api/configuration/preferences",
        csrf_token,
        json={"timezone": "America/Los_Angeles"},
    )
    assert utc.json["current_date"] == "2026-01-01"
    assert pacific.json["current_date"] == "2025-12-31"
