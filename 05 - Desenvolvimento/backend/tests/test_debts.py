from datetime import date, timedelta

from sqlalchemy import text

from app import db


def register(client, email="dividas@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Pessoa Devedora",
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"], response.json["csrf_token"]


def setup_account(client, csrf_token):
    configuration = client.get("/api/configuration").json
    today = configuration["preferences"]["current_date"]
    account_response = client.post(
        "/api/configuration/accounts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Conta de testes",
            "kind": "account",
            "opening_balance_cents": 1000000,
            "opening_balance_date": today,
        },
    )
    assert account_response.status_code == 201, account_response.json
    return today, account_response.json


def create_debt(client, csrf_token, today, **overrides):
    configuration = client.get("/api/configuration").json
    payload = {
        "name": "Empréstimo pessoal",
        "creditor": "Banco de teste",
        "original_amount_cents": 1000000,
        "installment_amount_cents": 55000,
        "installment_count": 12,
        "opening_paid_installment_count": 5,
        "due_day": int(today[8:10]),
    }
    payload.update(overrides)
    response = client.post(
        "/api/debts",
        headers={"X-CSRF-Token": csrf_token},
        json=payload,
    )
    assert response.status_code == 201, response.json
    return response.json


def current_balance(client, account_id):
    accounts = client.get("/api/configuration").json["accounts"]
    return next(account["current_balance_cents"] for account in accounts if account["id"] == account_id)


def test_debt_generates_linked_expenses_and_uses_pa20_for_balance(client):
    _, csrf_token = register(client)
    today, account = setup_account(client, csrf_token)
    debt = create_debt(client, csrf_token, today)

    assert debt["paid_installment_count"] == 5
    assert debt["remaining_installment_count"] == 7
    assert debt["debt_balance_cents"] == 385000
    assert debt["amortized_amount_cents"] == 275000
    assert len(debt["installments"]) == 7
    due_dates = [item["due_date"] for item in debt["installments"]]
    assert due_dates == sorted(due_dates)
    assert len(set(due_dates)) == 7

    expenses = client.get("/api/expenses").json["items"]
    linked = [item for item in expenses if item["origin"] == "debt"]
    assert len(linked) == 7
    assert len({item["debt_installment_id"] for item in linked}) == 7
    assert all(item["status"] == "pending" for item in linked)
    assert all(item["account_id"] is None for item in linked)
    assert current_balance(client, account["id"]) == 1000000


def test_paying_debt_installment_updates_linked_expense_once_and_settles(client):
    _, csrf_token = register(client)
    today, account = setup_account(client, csrf_token)
    debt = create_debt(client, csrf_token, today)
    headers = {"X-CSRF-Token": csrf_token}
    installment = debt["installments"][0]
    url = (
        f"/api/debts/{debt['id']}/installments/{installment['id']}/pay"
    )
    payload = {"paid_date": today, "account_id": account["id"]}

    paid = client.post(url, headers=headers, json=payload)
    assert paid.status_code == 200, paid.json
    assert paid.json["paid_installment_count"] == 6
    assert paid.json["remaining_installment_count"] == 6
    assert paid.json["debt_balance_cents"] == 330000
    assert current_balance(client, account["id"]) == 945000

    duplicate = client.post(url, headers=headers, json=payload)
    assert duplicate.status_code == 400
    assert current_balance(client, account["id"]) == 945000

    expense = next(
        item
        for item in client.get("/api/expenses").json["items"]
        if item["debt_installment_id"] == installment["id"]
    )
    assert expense["status"] == "paid"
    assert expense["paid_date"] == today

    current = paid.json
    for remaining in current["installments"]:
        if remaining["status"] == "pending":
            response = client.post(
                f"/api/debts/{debt['id']}/installments/{remaining['id']}/pay",
                headers=headers,
                json=payload,
            )
            assert response.status_code == 200, response.json
            current = response.json
    assert current["status"] == "settled"
    assert current["remaining_installment_count"] == 0
    assert current["debt_balance_cents"] == 0
    assert len(
        [
            item
            for item in client.get("/api/expenses").json["items"]
            if item["origin"] == "debt"
        ]
    ) == 7
    assert current_balance(client, account["id"]) == 615000


def test_debt_rejects_invalid_paid_count_and_isolates_users(client):
    first_user, csrf_token = register(client)
    today, _ = setup_account(client, csrf_token)
    invalid = client.post(
        "/api/debts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Inválida",
            "creditor": "Banco",
            "original_amount_cents": 10000,
            "installment_amount_cents": 1000,
            "installment_count": 5,
            "opening_paid_installment_count": 6,
            "due_day": 10,
        },
    )
    assert invalid.status_code == 400
    oversized = client.post(
        "/api/debts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Acima do limite",
            "creditor": "Banco",
            "original_amount_cents": 100_000_000_000,
            "installment_amount_cents": 1000,
            "installment_count": 5,
            "opening_paid_installment_count": 0,
            "due_day": 10,
        },
    )
    assert oversized.status_code == 400
    assert "999.999.999,99" in oversized.json["error"]
    assert client.get("/api/debts").json["items"] == []

    debt = create_debt(client, csrf_token, today)
    other_client = client.application.test_client()
    _, other_csrf = register(other_client, "outra-divida@example.com")
    assert other_client.get("/api/debts").json["items"] == []
    assert first_user == client.get("/api/auth/session").json["user"]["id"]
    blocked = other_client.post(
        f"/api/debts/{debt['id']}/installments/{debt['installments'][0]['id']}/pay",
        headers={"X-CSRF-Token": other_csrf},
        json={"paid_date": today, "account_id": 1},
    )
    assert blocked.status_code == 404


def test_paying_linked_expense_updates_debt_without_creating_another_expense(client):
    _, csrf_token = register(client)
    today, account = setup_account(client, csrf_token)
    debt = create_debt(
        client,
        csrf_token,
        today,
        installment_count=1,
        opening_paid_installment_count=0,
    )
    installment = debt["installments"][0]
    headers = {"X-CSRF-Token": csrf_token}
    expense = next(
        item
        for item in client.get("/api/expenses").json["items"]
        if item["debt_installment_id"] == installment["id"]
    )

    response = client.post(
        f"/api/expenses/{expense['id']}/pay",
        headers=headers,
        json={"paid_date": today, "account_id": account["id"]},
    )
    assert response.status_code == 200, response.json
    debt_after = client.get("/api/debts").json["items"][0]
    assert debt_after["status"] == "settled"
    assert debt_after["paid_installment_count"] == 1
    assert debt_after["debt_balance_cents"] == 0
    assert current_balance(client, account["id"]) == 945000
    linked_expenses = [
        item
        for item in client.get("/api/expenses").json["items"]
        if item["origin"] == "debt"
    ]
    assert len(linked_expenses) == 1
    assert linked_expenses[0]["status"] == "paid"


def test_manual_expense_matching_a_debt_installment_is_rejected(client):
    _, csrf_token = register(client)
    today, account = setup_account(client, csrf_token)
    debt = create_debt(
        client,
        csrf_token,
        today,
        installment_count=1,
        opening_paid_installment_count=0,
    )
    configuration = client.get("/api/configuration").json
    category = next(
        item
        for item in configuration["categories"]
        if item["name"] == "Dívidas" and item["nature"] == "expense"
    )
    payment_method = next(
        item for item in configuration["payment_methods"] if not item["is_credit_card"]
    )
    installment = debt["installments"][0]
    headers = {"X-CSRF-Token": csrf_token}

    duplicate = client.post(
        "/api/expenses",
        headers=headers,
        json={
            "description": "Empréstimo pessoal parcela",
            "amount_cents": installment["amount_cents"],
            "transaction_date": installment["due_date"],
            "due_date": installment["due_date"],
            "category_id": category["id"],
            "subcategory_id": None,
            "expense_type": "fixed",
            "payment_method_id": payment_method["id"],
            "account_id": account["id"],
            "status": "pending",
        },
    )
    assert duplicate.status_code == 400
    assert "use a despesa vinculada" in duplicate.json["error"]
    linked = [
        item
        for item in client.get("/api/expenses").json["items"]
        if item["origin"] == "debt"
    ]
    assert len(linked) == 1


def test_due_alerts_and_fully_paid_opening_snapshot(app, client):
    _, csrf_token = register(client)
    today, account = setup_account(client, csrf_token)
    settled = create_debt(
        client,
        csrf_token,
        today,
        installment_count=2,
        opening_paid_installment_count=2,
    )
    assert settled["status"] == "settled"
    assert settled["remaining_installment_count"] == 0
    assert settled["installments"] == []
    assert client.get("/api/expenses").json["items"] == []
    assert current_balance(client, account["id"]) == 1000000

    active = create_debt(
        client,
        csrf_token,
        today,
        name="Dívida em atraso",
        installment_count=1,
        opening_paid_installment_count=0,
    )
    installment_id = active["installments"][0]["id"]
    due_in_seven_days = (date.fromisoformat(today) + timedelta(days=7)).isoformat()
    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE debt_installments SET due_date = :due_date
                    WHERE id = :id
                    """
                ),
                {"id": installment_id, "due_date": due_in_seven_days},
            )
            connection.execute(
                text(
                    """
                    UPDATE expenses SET due_date = :due_date,
                        transaction_date = :due_date, competence = :competence
                    WHERE debt_installment_id = :id
                    """
                ),
                {
                    "id": installment_id,
                    "due_date": due_in_seven_days,
                    "competence": due_in_seven_days[:7],
                },
            )
    due_soon = next(
        item
        for item in client.get("/api/debts").json["items"]
        if item["id"] == active["id"]
    )
    assert due_soon["alert"] == "due_soon"
    assert due_soon["installments"][0]["due_soon"] is True
    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE debt_installments SET due_date = '2000-01-01'
                    WHERE id = :id
                    """
                ),
                {"id": installment_id},
            )
            connection.execute(
                text(
                    """
                    UPDATE expenses SET due_date = '2000-01-01',
                        transaction_date = '2000-01-01', competence = '2000-01'
                    WHERE debt_installment_id = :id
                    """
                ),
                {"id": installment_id},
            )
    overdue = next(
        item
        for item in client.get("/api/debts").json["items"]
        if item["id"] == active["id"]
    )
    assert overdue["alert"] == "overdue"
    assert overdue["overdue_installment_count"] == 1
    assert overdue["installments"][0]["overdue"] is True
