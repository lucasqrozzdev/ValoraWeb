from datetime import date, timedelta

import pytest
from sqlalchemy import text

from app import db
from app.expenses.service import ExpenseService
from app.repositories import RepositoryValidationError


def register(client, email="despesas@example.com"):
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
    return response.json["user"]["id"], response.json["csrf_token"]


def setup_finances(client, csrf_token, opening_balance_cents=20000):
    headers = {"X-CSRF-Token": csrf_token}
    configuration = client.get("/api/configuration").json
    today = configuration["preferences"]["current_date"]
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
            for item in configuration["categories"]
            if item["nature"] == "expense" and item["active"]
        ],
        "methods": [
            item
            for item in configuration["payment_methods"]
            if item["active"] and not item["is_credit_card"]
        ],
    }


def current_month_dates(today):
    month_start = date.fromisoformat(today).replace(day=1)
    next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    month_end = next_month - timedelta(days=1)
    return month_start.isoformat(), month_end.isoformat(), next_month.isoformat()


def expense_payload(finances, **overrides):
    return {
        "description": "Despesa de teste",
        "amount_cents": 5000,
        "transaction_date": finances["today"],
        "due_date": finances["today"],
        "category_id": finances["categories"][0]["id"],
        "subcategory_id": None,
        "expense_type": "variable",
        "payment_method_id": finances["methods"][0]["id"],
        "account_id": finances["account"]["id"],
        "status": "pending",
        "paid_date": None,
        "notes": None,
        **overrides,
    }


def current_balance(client, account_id):
    configuration = client.get("/api/configuration").json
    return next(
        account["current_balance_cents"]
        for account in configuration["accounts"]
        if account["id"] == account_id
    )


def test_manual_expense_validation_and_pending_payment_effect(client):
    user_id, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    account_id = finances["account"]["id"]
    initial_balance = current_balance(client, account_id)

    pending = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances),
    )
    zero_amount = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, amount_cents=0),
    )
    fractional_amount = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, amount_cents=10.5),
    )
    oversized_amount = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, amount_cents=100_000_000_000),
    )
    paid_without_date = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, status="paid"),
    )
    credit_method = next(
        item
        for item in client.get("/api/configuration").json["payment_methods"]
        if item["is_credit_card"]
    )
    credit_expense = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, payment_method_id=credit_method["id"]),
    )
    assert pending.status_code == 201, pending.json
    assert zero_amount.status_code == 400
    assert fractional_amount.status_code == 400
    assert oversized_amount.status_code == 400
    assert "999.999.999,99" in oversized_amount.json["error"]
    assert paid_without_date.status_code == 400
    assert credit_expense.status_code == 400
    assert current_balance(client, account_id) == initial_balance

    paid = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(
            finances,
            description="Despesa paga",
            status="paid",
            paid_date=finances["today"],
        ),
    )
    assert paid.status_code == 201, paid.json
    assert current_balance(client, account_id) == initial_balance - 5000


def test_subcategory_must_belong_to_selected_expense_category(client):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    categories = finances["categories"]
    first_subcategory = next(
        category["subcategories"][0]
        for category in categories
        if category["subcategories"]
    )
    unrelated_subcategory = next(
        category["subcategories"][0]
        for category in categories
        if category["id"] != next(
            owner["id"]
            for owner in categories
            if first_subcategory in owner["subcategories"]
        )
        and category["subcategories"]
    )
    response = client.post(
        "/api/expenses",
        headers={"X-CSRF-Token": csrf_token},
        json=expense_payload(
            finances,
            category_id=next(
                category["id"]
                for category in categories
                if first_subcategory in category["subcategories"]
            ),
            subcategory_id=unrelated_subcategory["id"],
        ),
    )
    assert response.status_code == 400
    assert "subcategoria" in response.json["error"].lower()


def test_combined_filters_show_overdue_only_after_due_date_and_sum_items(client):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    today = date.fromisoformat(finances["today"])
    yesterday = (today - timedelta(days=1)).isoformat()
    subcategory = next(
        category["subcategories"][0]
        for category in finances["categories"]
        if category["subcategories"]
    )
    category_id = next(
        category["id"]
        for category in finances["categories"]
        if subcategory in category["subcategories"]
    )
    for payload in (
        expense_payload(
            finances,
            description="Atrasada",
            amount_cents=1200,
            category_id=category_id,
            subcategory_id=subcategory["id"],
            due_date=yesterday,
        ),
        expense_payload(
            finances,
            description="Também atrasada",
            amount_cents=600,
            category_id=category_id,
            subcategory_id=subcategory["id"],
            due_date=yesterday,
        ),
        expense_payload(
            finances,
            description="Vence hoje",
            amount_cents=2300,
            category_id=category_id,
            subcategory_id=subcategory["id"],
        ),
        expense_payload(
            finances,
            description="Paga",
            amount_cents=800,
            category_id=category_id,
            subcategory_id=subcategory["id"],
            due_date=yesterday,
            status="paid",
            paid_date=finances["today"],
        ),
    ):
        response = client.post("/api/expenses", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    response = client.get(
        "/api/expenses",
        query_string={
            "from": yesterday,
            "to": finances["today"],
            "category_id": category_id,
            "subcategory_id": subcategory["id"],
            "expense_type": "variable",
            "payment_method_id": finances["methods"][0]["id"],
            "status": "overdue",
        },
    )
    assert response.status_code == 200
    assert {
        item["description"] for item in response.json["items"]
    } == {"Atrasada", "Também atrasada"}
    assert all(item["status"] == "overdue" for item in response.json["items"])
    assert response.json["total_amount_cents"] == 1800

    due_today = client.get(
        "/api/expenses",
        query_string={"from": finances["today"], "to": finances["today"]},
    ).json
    assert next(item for item in due_today["items"] if item["description"] == "Vence hoje")[
        "status"
    ] == "pending"
    assert next(item for item in due_today["items"] if item["description"] == "Paga")[
        "status"
    ] == "paid"


def test_advanced_expense_filters_scope_items_and_totals(client):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    for payload in (
        expense_payload(
            finances,
            description="Aluguel escritório",
            amount_cents=2500,
        ),
        expense_payload(
            finances,
            description="Compra mercado",
            amount_cents=8000,
        ),
    ):
        response = client.post("/api/expenses", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    response = client.get(
        "/api/expenses",
        query_string={
            "inicio": finances["today"],
            "fim": finances["today"],
            "advanced_from": finances["today"],
            "advanced_to": finances["today"],
            "description": "aluguel",
            "account_id": finances["account"]["id"],
            "origin": "manual",
            "min_amount_cents": 2000,
            "max_amount_cents": 3000,
            "status": "pending",
        },
    )

    assert response.status_code == 200
    assert [item["description"] for item in response.json["items"]] == [
        "Aluguel escritório"
    ]
    assert response.json["total_amount_cents"] == 2500


def test_period_filter_scopes_expenses_and_returns_status_totals(app, client):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    period_start, period_end, next_month = current_month_dates(finances["today"])
    headers = {"X-CSRF-Token": csrf_token}
    for payload in (
        expense_payload(
            finances,
            description="Paga no período",
            amount_cents=1000,
            transaction_date=period_start,
            due_date=period_start,
            status="paid",
            paid_date=finances["today"],
        ),
        expense_payload(
            finances,
            description="Pendente no período",
            amount_cents=2000,
            transaction_date=finances["today"],
            due_date=finances["today"],
        ),
        expense_payload(
            finances,
            description="Fora do período",
            amount_cents=7000,
            transaction_date=next_month,
            due_date=next_month,
        ),
    ):
        response = client.post("/api/expenses", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    other_client = app.test_client()
    _, other_csrf = register(other_client, "outra-pessoa@example.com")
    other_finances = setup_finances(other_client, other_csrf)
    other_response = other_client.post(
        "/api/expenses",
        headers={"X-CSRF-Token": other_csrf},
        json=expense_payload(
            other_finances,
            description="Despesa de outra pessoa",
            amount_cents=9000,
            transaction_date=period_start,
            due_date=period_start,
        ),
    )
    assert other_response.status_code == 201, other_response.json

    result = client.get(
        "/api/expenses",
        query_string={"inicio": period_start, "fim": period_end},
    ).json

    assert {item["description"] for item in result["items"]} == {
        "Paga no período",
        "Pendente no período",
    }
    assert result["total_paid_cents"] == 1000
    assert result["total_pending_cents"] == 2000
    assert result["total_expected_cents"] == result["total_amount_cents"] == 3000


def test_expense_period_uses_due_and_payment_dates(client):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    period_start, period_end, next_month = current_month_dates(finances["today"])
    previous_month = (
        date.fromisoformat(period_start) - timedelta(days=1)
    ).isoformat()
    headers = {"X-CSRF-Token": csrf_token}
    for payload in (
        expense_payload(
            finances,
            description="Lançada antes, vence no período",
            amount_cents=1000,
            transaction_date=previous_month,
            due_date=period_start,
        ),
        expense_payload(
            finances,
            description="Lançada no período, vence depois",
            amount_cents=2000,
            transaction_date=period_start,
            due_date=next_month,
        ),
        expense_payload(
            finances,
            description="Paga no período, lançada antes",
            amount_cents=3000,
            transaction_date=previous_month,
            due_date=previous_month,
            status="paid",
            paid_date=finances["today"],
        ),
    ):
        response = client.post("/api/expenses", headers=headers, json=payload)
        assert response.status_code == 201, response.json

    result = client.get(
        "/api/expenses",
        query_string={"inicio": period_start, "fim": period_end},
    ).json

    assert {item["description"] for item in result["items"]} == {
        "Lançada antes, vence no período",
        "Paga no período, lançada antes",
    }
    assert result["total_paid_cents"] == 3000
    assert result["total_pending_cents"] == 1000
    assert result["total_expected_cents"] == 4000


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
def test_expense_period_rejects_invalid_ranges(client, query, message):
    register(client)
    response = client.get("/api/expenses", query_string=query)
    assert response.status_code == 400
    assert message in response.json["error"]


def test_payment_is_idempotent_updates_balance_and_deletes_with_audit(client, app):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    account_id = finances["account"]["id"]
    initial_balance = current_balance(client, account_id)
    created = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(finances, due_date="2024-01-01"),
    )
    assert created.status_code == 201, created.json
    expense_id = created.json["id"]

    payment = {"paid_date": finances["today"], "account_id": account_id}
    first = client.post(
        f"/api/expenses/{expense_id}/pay", headers=headers, json=payment
    )
    second = client.post(
        f"/api/expenses/{expense_id}/pay", headers=headers, json=payment
    )
    assert first.status_code == second.status_code == 200
    assert first.json["status"] == second.json["status"] == "paid"
    assert current_balance(client, account_id) == initial_balance - 5000

    no_confirmation = client.delete(
        f"/api/expenses/{expense_id}",
        headers=headers,
        json={"confirmed": False},
    )
    assert no_confirmation.status_code == 400
    deleted = client.delete(
        f"/api/expenses/{expense_id}",
        headers=headers,
        json={"confirmed": True},
    )
    assert deleted.status_code == 200
    assert client.get("/api/expenses").json["items"] == []
    assert current_balance(client, account_id) == initial_balance
    with app.app_context():
        actions = db.engine.connect().execute(
            text(
                "SELECT action FROM audit_events "
                "WHERE entity_type = 'expenses' AND entity_id = :expense_id "
                "ORDER BY id"
            ),
            {"expense_id": expense_id},
        ).scalars().all()
    assert actions == ["create", "update", "soft_delete"]


def test_manual_edit_updates_paid_balance_and_records_are_user_scoped(client, app):
    _, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    created = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(
            finances, status="paid", paid_date=finances["today"]
        ),
    )
    assert created.status_code == 201, created.json
    account_id = finances["account"]["id"]
    original_balance = current_balance(client, account_id)

    updated = client.patch(
        f"/api/expenses/{created.json['id']}",
        headers=headers,
        json={"amount_cents": 7500},
    )
    assert updated.status_code == 200
    assert current_balance(client, account_id) == original_balance - 2500

    other_client = app.test_client()
    _, other_csrf = register(other_client, "outra-despesa@example.com")
    assert other_client.get("/api/expenses").json["items"] == []
    assert other_client.patch(
        f"/api/expenses/{created.json['id']}",
        headers={"X-CSRF-Token": other_csrf},
        json={"amount_cents": 100},
    ).status_code == 404


def test_debt_expense_payment_updates_installment_once(client, app, repository):
    user_id, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    debt = repository.create(
        "debts",
        user_id,
        {
            "name": "Empréstimo",
            "creditor": "Credor",
            "original_amount_cents": 5000,
            "installment_amount_cents": 5000,
            "installment_count": 1,
        },
    )
    installment = repository.create(
        "debt_installments",
        user_id,
        {
            "debt_id": debt["id"],
            "installment_number": 1,
            "due_date": finances["today"],
            "amount_cents": 5000,
            "status": "pending",
        },
    )
    expense = repository.create(
        "expenses",
        user_id,
        {
            **expense_payload(finances),
            "competence": finances["today"][:7],
            "origin": "debt",
            "debt_installment_id": installment["id"],
        },
    )
    before_balance = current_balance(client, finances["account"]["id"])
    payment = {
        "paid_date": finances["today"],
        "account_id": finances["account"]["id"],
    }
    first = client.post(
        f"/api/expenses/{expense['id']}/pay",
        headers={"X-CSRF-Token": csrf_token},
        json=payment,
    )
    second = client.post(
        f"/api/expenses/{expense['id']}/pay",
        headers={"X-CSRF-Token": csrf_token},
        json=payment,
    )
    assert first.status_code == second.status_code == 200
    assert current_balance(client, finances["account"]["id"]) == before_balance - 5000
    assert repository.get(
        "debt_installments", user_id, installment["id"]
    )["status"] == "paid"


def test_card_expenses_are_read_only_in_the_expense_module():
    class CardExpenseRepository:
        @staticmethod
        def get(entity, _user_id, _record_id):
            assert entity == "expenses"
            return {"origin": "card", "status": "pending"}

    service = ExpenseService(CardExpenseRepository())
    with pytest.raises(RepositoryValidationError, match="cartão"):
        service.update_expense(1, 1, {})
    with pytest.raises(RepositoryValidationError, match="cartão"):
        service.delete_expense(1, 1)
    with pytest.raises(RepositoryValidationError, match="fatura"):
        service.pay_expense(
            1,
            1,
            {"paid_date": "2026-01-01", "account_id": 1},
        )


@pytest.mark.parametrize(
    ("frequency", "start_date", "end_date", "expected_dates"),
    [
        ("monthly", "2024-01-31", "2024-03-31", ["2024-02-29", "2024-03-31"]),
        ("yearly", "2024-02-29", "2025-02-28", ["2025-02-28"]),
    ],
)
def test_monthly_and_yearly_recurrences_respect_end_date(
    client, frequency, start_date, end_date, expected_dates
):
    _, csrf_token = register(client, f"{frequency}@example.com")
    finances = setup_finances(client, csrf_token)
    created = client.post(
        "/api/expenses",
        headers={"X-CSRF-Token": csrf_token},
        json=expense_payload(
            finances,
            transaction_date=start_date,
            due_date=start_date,
            recurrence_frequency=frequency,
            recurrence_end_date=end_date,
        ),
    )
    assert created.status_code == 201, created.json

    generated = client.post(
        "/api/expenses/recurrences/generate",
        headers={"X-CSRF-Token": csrf_token},
        json={"through_date": "2026-03-01"},
    )
    assert generated.status_code == 200, generated.json
    assert generated.json["generated_count"] == len(expected_dates)
    dates = sorted(
        item["due_date"]
        for item in client.get("/api/expenses").json["items"]
        if item["id"] != created.json["id"]
    )
    assert dates == expected_dates


def test_weekly_recurrence_is_idempotent_and_updates_only_future_pending(
    client, repository
):
    user_id, csrf_token = register(client)
    finances = setup_finances(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}
    created = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(
            finances,
            transaction_date="2024-01-01",
            due_date="2024-01-01",
            recurrence_frequency="weekly",
        ),
    )
    assert created.status_code == 201, created.json
    first_run = client.post(
        "/api/expenses/recurrences/generate",
        headers=headers,
        json={"through_date": "2024-02-01"},
    )
    repeated = client.post(
        "/api/expenses/recurrences/generate",
        headers=headers,
        json={"through_date": "2024-02-01"},
    )
    assert first_run.status_code == repeated.status_code == 200
    assert first_run.json["generated_count"] == 4
    assert repeated.json["generated_count"] == 0
    assert len(client.get("/api/expenses").json["items"]) == 5

    current_date = date.fromisoformat(finances["today"])
    second_series = client.post(
        "/api/expenses",
        headers=headers,
        json=expense_payload(
            finances,
            description="Série atual",
            transaction_date=finances["today"],
            due_date=finances["today"],
            recurrence_frequency="weekly",
        ),
    )
    assert second_series.status_code == 201, second_series.json
    future_through = (current_date + timedelta(days=14)).isoformat()
    generated = client.post(
        "/api/expenses/recurrences/generate",
        headers=headers,
        json={"through_date": future_through},
    )
    assert generated.status_code == 200, generated.json
    current_items = client.get("/api/expenses").json["items"]
    future_paid = next(
        item
        for item in current_items
        if item["recurrence_id"] == second_series.json["recurrence_id"]
        and item["due_date"] == future_through
    )
    paid = client.post(
        f"/api/expenses/{future_paid['id']}/pay",
        headers=headers,
        json={
            "paid_date": finances["today"],
            "account_id": finances["account"]["id"],
        },
    )
    assert paid.status_code == 200
    changed = client.patch(
        f"/api/expenses/{second_series.json['id']}",
        headers=headers,
        json={
            "amount_cents": 7000,
            "recurrence_frequency": "monthly",
            "apply_to_future": True,
        },
    )
    assert changed.status_code == 200, changed.json
    updated_items = [
        item
        for item in client.get("/api/expenses").json["items"]
        if item["recurrence_id"] == second_series.json["recurrence_id"]
    ]
    still_paid = next(item for item in updated_items if item["id"] == future_paid["id"])
    assert (
        still_paid["status"],
        still_paid["amount_cents"],
        still_paid["due_date"],
    ) == ("paid", 5000, future_through)
    assert [
        item["amount_cents"]
        for item in updated_items
        if item["status"] == "pending" and item["id"] != second_series.json["id"]
    ] == [7000]
    assert repository.get(
        "recurrences", user_id, second_series.json["recurrence_id"]
    )["frequency"] == "monthly"
