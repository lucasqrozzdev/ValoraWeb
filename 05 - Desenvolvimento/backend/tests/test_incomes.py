from datetime import date, timedelta

import pytest
from sqlalchemy import text

from app import db


def register(client, email="receitas@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Pessoa de Teste",
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["csrf_token"]


def setup_finances(client, csrf_token, opening_balance_cents=20000):
    headers = {"X-CSRF-Token": csrf_token}
    preferences = client.get("/api/configuration").json
    today = preferences["preferences"]["current_date"]
    account_response = client.post(
        "/api/configuration/accounts",
        headers=headers,
        json={
            "name": "Conta de testes",
            "kind": "account",
            "opening_balance_cents": opening_balance_cents,
            "opening_balance_date": today,
        },
    )
    assert account_response.status_code == 201, account_response.json
    return {
        "today": today,
        "account": account_response.json,
        "categories": [
            item
            for item in preferences["categories"]
            if item["nature"] == "income" and item["active"]
        ],
        "origins": preferences["income_origins"],
    }


def current_month_dates(today):
    month_start = date.fromisoformat(today).replace(day=1)
    next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    month_end = next_month - timedelta(days=1)
    return month_start.isoformat(), month_end.isoformat(), next_month.isoformat()


def income_payload(finances, **overrides):
    values = {
        "description": "Receita de teste",
        "amount_cents": 5000,
        "expected_date": finances["today"],
        "category_id": finances["categories"][0]["id"],
        "origin_id": finances["origins"][0]["id"],
        "account_id": finances["account"]["id"],
        "status": "pending",
        "received_date": None,
    }
    return {**values, **overrides}


def current_balance(client, account_id):
    configuration = client.get("/api/configuration").json
    return next(
        account["current_balance_cents"]
        for account in configuration["accounts"]
        if account["id"] == account_id
    )


def test_pending_income_does_not_change_balance_and_receipt_is_idempotent(
    client,
):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    account_id = finances["account"]["id"]
    initial_balance = current_balance(client, account_id)
    headers = {"X-CSRF-Token": csrf_token}
    response = client.post(
        "/api/incomes", headers=headers, json=income_payload(finances)
    )
    assert response.status_code == 201, response.json
    income_id = response.json["id"]
    assert current_balance(client, account_id) == initial_balance

    receipt = {
        "received_date": finances["today"],
        "account_id": account_id,
    }
    first = client.post(
        f"/api/incomes/{income_id}/receive", headers=headers, json=receipt
    )
    second = client.post(
        f"/api/incomes/{income_id}/receive", headers=headers, json=receipt
    )

    assert first.status_code == second.status_code == 200
    assert first.json["status"] == second.json["status"] == "received"
    assert current_balance(client, account_id) == initial_balance + 5000


def test_received_income_requires_date_and_positive_integer_cents(client):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    missing_date = client.post(
        "/api/incomes",
        headers=headers,
        json=income_payload(
            finances, status="received", received_date=None
        ),
    )
    non_positive = client.post(
        "/api/incomes",
        headers=headers,
        json=income_payload(finances, amount_cents=0),
    )
    floating_value = client.post(
        "/api/incomes",
        headers=headers,
        json=income_payload(finances, amount_cents=10.5),
    )
    oversized_value = client.post(
        "/api/incomes",
        headers=headers,
        json=income_payload(finances, amount_cents=100_000_000_000),
    )

    assert missing_date.status_code == 400
    assert "recebimento" in missing_date.json["error"].lower()
    assert non_positive.status_code == 400
    assert floating_value.status_code == 400
    assert oversized_value.status_code == 400
    assert "999.999.999,99" in oversized_value.json["error"]


def test_combined_income_filters_return_matching_list_and_sum(client):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    second_category = next(
        category
        for category in finances["categories"]
        if category["id"] != finances["categories"][0]["id"]
    )
    second_origin = next(
        origin
        for origin in finances["origins"]
        if origin["id"] != finances["origins"][0]["id"]
    )
    for payload in (
        income_payload(finances, amount_cents=1200),
        income_payload(finances, description="Outra receita", amount_cents=2300),
        income_payload(
            finances,
            description="Não corresponde",
            amount_cents=900,
            origin_id=second_origin["id"],
        ),
        income_payload(
            finances,
            description="Outra categoria",
            amount_cents=800,
            category_id=second_category["id"],
        ),
    ):
        response = client.post("/api/incomes", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    response = client.get(
        "/api/incomes",
        query_string={
            "from": finances["today"],
            "to": finances["today"],
            "category_id": finances["categories"][0]["id"],
            "origin_id": finances["origins"][0]["id"],
            "status": "pending",
        },
    )

    assert response.status_code == 200
    assert len(response.json["items"]) == 2
    assert response.json["total_amount_cents"] == sum(
        item["amount_cents"] for item in response.json["items"]
    ) == 3500


def test_period_filter_scopes_income_items_and_returns_status_totals(app, client):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    period_start, period_end, next_month = current_month_dates(finances["today"])
    headers = {"X-CSRF-Token": csrf_token}
    for payload in (
        income_payload(
            finances,
            description="Recebida no período",
            amount_cents=1000,
            expected_date=period_start,
            status="received",
            received_date=finances["today"],
        ),
        income_payload(
            finances,
            description="Pendente no período",
            amount_cents=2000,
            expected_date=finances["today"],
        ),
        income_payload(
            finances,
            description="Fora do período",
            amount_cents=7000,
            expected_date=next_month,
        ),
    ):
        response = client.post("/api/incomes", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    other_client = app.test_client()
    other_csrf = register(other_client, "outra-pessoa@example.com")
    other_finances = setup_finances(other_client, other_csrf)
    other_response = other_client.post(
        "/api/incomes",
        headers={"X-CSRF-Token": other_csrf},
        json=income_payload(
            other_finances,
            description="Receita de outra pessoa",
            amount_cents=9000,
            expected_date=period_start,
        ),
    )
    assert other_response.status_code == 201, other_response.json

    result = client.get(
        "/api/incomes",
        query_string={"inicio": period_start, "fim": period_end},
    ).json

    assert {item["description"] for item in result["items"]} == {
        "Recebida no período",
        "Pendente no período",
    }
    assert result["total_received_cents"] == 1000
    assert result["total_pending_cents"] == 2000
    assert result["total_expected_cents"] == result["total_amount_cents"] == 3000


def test_advanced_income_filters_scope_items_and_totals(client):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    account_response = client.post(
        "/api/configuration/accounts",
        headers=headers,
        json={
            "name": "Outra conta",
            "kind": "account",
            "opening_balance_cents": 0,
            "opening_balance_date": finances["today"],
        },
    )
    assert account_response.status_code == 201
    for payload in (
        income_payload(
            finances,
            description="Consultoria mensal",
            amount_cents=2500,
        ),
        income_payload(
            finances,
            description="Bônus anual",
            amount_cents=8000,
        ),
        income_payload(
            finances,
            description="Consultoria em outra conta",
            amount_cents=2700,
            account_id=account_response.json["id"],
        ),
    ):
        response = client.post("/api/incomes", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    response = client.get(
        "/api/incomes",
        query_string={
            "inicio": finances["today"],
            "fim": finances["today"],
            "advanced_from": finances["today"],
            "advanced_to": finances["today"],
            "description": "consultoria",
            "account_id": finances["account"]["id"],
            "min_amount_cents": 2000,
            "max_amount_cents": 3000,
            "status": "pending",
        },
    )

    assert response.status_code == 200
    assert [item["description"] for item in response.json["items"]] == [
        "Consultoria mensal"
    ]
    assert response.json["total_amount_cents"] == 2500


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ({"inicio": "2026-01-01"}, "datas inicial e final"),
        (
            {"inicio": "2026-02-30", "fim": "2026-03-01"},
            "data válida",
        ),
        (
            {"inicio": "2026-03-01", "fim": "2026-02-28"},
            "posterior",
        ),
        (
            {"inicio": "2020-01-01", "fim": "2025-01-02"},
            "cinco anos",
        ),
    ],
)
def test_income_period_rejects_invalid_ranges(client, query, message):
    register(client)
    response = client.get("/api/incomes", query_string=query)
    assert response.status_code == 400
    assert message in response.json["error"]


def test_edit_delete_audit_and_owner_isolation(client, app):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    payload = income_payload(
        finances,
        amount_cents=9000,
        status="received",
        received_date=finances["today"],
    )
    created = client.post("/api/incomes", headers=headers, json=payload)
    assert created.status_code == 201, created.json
    income_id = created.json["id"]
    original_balance = current_balance(client, finances["account"]["id"])

    updated = client.patch(
        f"/api/incomes/{income_id}",
        headers=headers,
        json={"amount_cents": 12500},
    )
    assert updated.status_code == 200
    assert current_balance(client, finances["account"]["id"]) == original_balance + 3500

    not_confirmed = client.delete(
        f"/api/incomes/{income_id}",
        headers=headers,
        json={"confirmed": False},
    )
    assert not_confirmed.status_code == 400
    deleted = client.delete(
        f"/api/incomes/{income_id}",
        headers=headers,
        json={"confirmed": True},
    )
    assert deleted.status_code == 200
    assert client.get("/api/incomes").json["items"] == []
    assert current_balance(client, finances["account"]["id"]) == (
        original_balance - 9000
    )

    other_client = app.test_client()
    other_csrf = register(other_client, "outra-pessoa@example.com")
    other_headers = {"X-CSRF-Token": other_csrf}
    assert other_client.get("/api/incomes").json["items"] == []
    assert other_client.patch(
        f"/api/incomes/{income_id}",
        headers=other_headers,
        json={"amount_cents": 1},
    ).status_code == 404
    with app.app_context():
        actions = db.engine.connect().execute(
            text(
                "SELECT action FROM audit_events "
                "WHERE entity_type = 'incomes' AND entity_id = :income_id "
                "ORDER BY id"
            ),
            {"income_id": income_id},
        ).scalars().all()
    assert actions == ["create", "update", "soft_delete"]


def test_weekly_recurrence_is_idempotent_and_updates_only_future_pending(client):
    csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    created = client.post(
        "/api/incomes",
        headers=headers,
        json=income_payload(
            finances,
            recurrence_frequency="weekly",
            recurrence_end_date=None,
        ),
    )
    assert created.status_code == 201, created.json
    start_date = date.fromisoformat(finances["today"])
    through_date = (start_date + timedelta(days=14)).isoformat()

    first_run = client.post(
        "/api/incomes/recurrences/generate",
        headers=headers,
        json={"through_date": through_date},
    )
    repeated_run = client.post(
        "/api/incomes/recurrences/generate",
        headers=headers,
        json={"through_date": through_date},
    )

    assert first_run.status_code == repeated_run.status_code == 200
    assert first_run.json["generated_count"] == 2
    assert repeated_run.json["generated_count"] == 0
    future_items = client.get("/api/incomes").json["items"]
    assert len(future_items) == 3

    future_received = next(
        item for item in future_items if item["expected_date"] == through_date
    )
    received = client.post(
        f"/api/incomes/{future_received['id']}/receive",
        headers=headers,
        json={
            "received_date": finances["today"],
            "account_id": finances["account"]["id"],
        },
    )
    assert received.status_code == 200
    changed = client.patch(
        f"/api/incomes/{created.json['id']}",
        headers=headers,
        json={
            "amount_cents": 7000,
            "apply_to_future": True,
        },
    )
    assert changed.status_code == 200
    updated_items = client.get("/api/incomes").json["items"]
    by_id = {item["id"]: item for item in updated_items}
    assert by_id[future_received["id"]]["amount_cents"] == 5000
    assert [
        item["amount_cents"]
        for item in updated_items
        if item["status"] == "pending" and item["id"] != created.json["id"]
    ] == [7000]
