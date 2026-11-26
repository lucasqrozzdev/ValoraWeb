from datetime import date, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db
from app.cards.service import CardService, invoice_dates, next_closing_date
from app.repositories import RepositoryValidationError


def register(client, email="cartoes@example.com"):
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


def create_institution(client, csrf_token, name="Banco de testes"):
    response = client.post(
        "/api/configuration/institutions",
        headers={"X-CSRF-Token": csrf_token},
        json={"name": name},
    )
    assert response.status_code == 201, response.json
    return response.json


def card_payload(institution_id, **overrides):
    return {
        "name": "Cartão principal",
        "institution_id": institution_id,
        "credit_limit_cents": 500000,
        "closing_day": 20,
        "due_day": 5,
        **overrides,
    }


def create_card(client, csrf_token, institution_id, **overrides):
    response = client.post(
        "/api/cards",
        headers={"X-CSRF-Token": csrf_token},
        json=card_payload(institution_id, **overrides),
    )
    assert response.status_code == 201, response.json
    return response.json


def create_invoice(repository, user_id, card_id, competence, closing, due, status="open", total=1):
    return repository.create(
        "invoices",
        user_id,
        {
            "card_id": card_id,
            "competence": competence,
            "closing_date": closing,
            "due_date": due,
            "total_amount_cents": total,
            "status": status,
        },
    )


def create_purchase(repository, user_id, card_id, category_id, **overrides):
    return repository.create(
        "purchases",
        user_id,
        {
            "card_id": card_id,
            "description": "Compra parcelada",
            "purchase_date": "2025-01-10",
            "total_amount_cents": 346000,
            "installment_count": 4,
            "category_id": category_id,
            "subcategory_id": None,
            **overrides,
        },
    )


def create_installment(
    repository, user_id, card_id, purchase_id, invoice_id, number, due, cents, status="billable"
):
    return repository.create(
        "purchase_installments",
        user_id,
        {
            "card_id": card_id,
            "purchase_id": purchase_id,
            "invoice_id": invoice_id,
            "installment_number": number,
            "due_date": due,
            "amount_cents": cents,
            "status": status,
        },
    )


def competence_offset(day, months):
    month_index = day.year * 12 + day.month - 1 + months
    year, month = divmod(month_index, 12)
    return f"{year:04d}-{month + 1:02d}"


def test_card_creation_validates_registered_institution_limit_days_and_name(client):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    headers = {"X-CSRF-Token": csrf_token}

    for overrides in (
        {"credit_limit_cents": 0},
        {"credit_limit_cents": 12.5},
        {"credit_limit_cents": 100_000_000_000},
        {"closing_day": 32},
        {"due_day": 0},
        {"closing_day_policy": "same_day"},
    ):
        response = client.post(
            "/api/cards",
            headers=headers,
            json=card_payload(institution["id"], **overrides),
        )
        assert response.status_code == 400
    unknown_institution = client.post(
        "/api/cards",
        headers=headers,
        json=card_payload(99999),
    )
    assert unknown_institution.status_code == 400

    created = create_card(client, csrf_token, institution["id"])
    assert created["user_id"] == user_id
    assert created["active"] == 1
    assert created["credit_limit_cents"] == 500000
    assert len(client.get(f"/api/cards/{created['id']}/history").json) == 1

    duplicate = client.post(
        "/api/cards",
        headers=headers,
        json=card_payload(institution["id"], name="cartão principal"),
    )
    assert duplicate.status_code == 400


def test_card_purchase_rejects_amounts_above_the_supported_limit():
    with pytest.raises(RepositoryValidationError, match="999.999.999,99"):
        CardService._clean_purchase(
            {
                "description": "Compra acima do limite",
                "purchase_date": "2025-01-10",
                "total_amount_cents": 100_000_000_000,
                "installment_count": 1,
                "category_id": 1,
            },
            creating=True,
        )


def test_cards_and_institutions_are_isolated_by_authenticated_user(client):
    _, first_token = register(client, "primeira@example.com")
    first_institution = create_institution(client, first_token, "Instituição A")
    first_card = create_card(client, first_token, first_institution["id"])

    other_client = client.application.test_client()
    _, second_token = register(other_client, "segunda@example.com")
    second_institution = create_institution(other_client, second_token, "Instituição B")
    second_card = create_card(
        other_client, second_token, second_institution["id"],
        name=first_card["name"],
    )

    assert [row["id"] for row in client.get("/api/cards").json] == [first_card["id"]]
    assert [row["id"] for row in other_client.get("/api/cards").json] == [
        second_card["id"]
    ]
    assert client.get(f"/api/cards/{second_card['id']}/panel").status_code == 404
    assert other_client.get(
        f"/api/cards/{first_card['id']}/history"
    ).status_code == 404


def test_parameter_changes_are_historic_and_only_update_open_invoice_dates(
    client, repository
):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(client, csrf_token, institution["id"])
    open_invoice = create_invoice(
        repository, user_id, card["id"], "2024-02", "2024-02-20", "2024-03-05"
    )
    closed_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        "2024-01",
        "2024-01-20",
        "2024-02-05",
        status="closed",
    )
    paid_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        "2024-03",
        "2024-03-20",
        "2024-04-05",
        status="paid",
    )
    configuration = client.get("/api/configuration").json
    category_id = next(
        category["id"]
        for category in configuration["categories"]
        if category["nature"] == "expense" and category["active"]
    )
    card_payment_method = next(
        method
        for method in configuration["payment_methods"]
        if method["active"] and method["is_credit_card"]
    )
    account_response = client.post(
        "/api/configuration/accounts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Conta de faturas",
            "kind": "account",
            "institution": "Banco de testes",
            "opening_balance_cents": 0,
            "opening_balance_date": configuration["preferences"]["current_date"],
        },
    )
    assert account_response.status_code == 201, account_response.json
    purchase = create_purchase(
        repository,
        user_id,
        card["id"],
        category_id,
        total_amount_cents=3000,
        installment_count=3,
    )
    open_installment = create_installment(
        repository,
        user_id,
        card["id"],
        purchase["id"],
        open_invoice["id"],
        1,
        "2024-03-05",
        1000,
    )
    closed_installment = create_installment(
        repository,
        user_id,
        card["id"],
        purchase["id"],
        closed_invoice["id"],
        2,
        "2024-02-05",
        1000,
        status="billed",
    )
    paid_installment = create_installment(
        repository,
        user_id,
        card["id"],
        purchase["id"],
        paid_invoice["id"],
        3,
        "2024-04-05",
        1000,
        status="paid",
    )
    with db.engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO expenses (
                    user_id, description, amount_cents, transaction_date,
                    due_date, competence, category_id, expense_type,
                    payment_method_id, account_id, status, origin,
                    purchase_installment_id
                ) VALUES (
                    :user_id, 'Parcela vinculada', 1000, '2024-02-20',
                    '2024-03-05', '2024-02', :category_id, 'variable',
                    :payment_method_id, :account_id, 'pending', 'card',
                    :installment_id
                )
                """
            ),
            {
                "user_id": user_id,
                "category_id": category_id,
                "payment_method_id": card_payment_method["id"],
                "account_id": account_response.json["id"],
                "installment_id": open_installment["id"],
            },
        )

    response = client.patch(
        f"/api/cards/{card['id']}",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "credit_limit_cents": 900000,
            "closing_day": 31,
            "due_day": 2,
            "closing_day_policy": "on_close",
        },
    )
    assert response.status_code == 200, response.json
    assert response.json["credit_limit_cents"] == 900000
    assert response.json["closing_day_policy"] == "on_close"

    with db.engine.connect() as connection:
        rows = {
            row["id"]: dict(row)
            for row in connection.execute(
                text("SELECT * FROM invoices WHERE user_id = :user_id"),
                {"user_id": user_id},
            ).mappings()
        }
        installment_dates = {
            row["id"]: row["due_date"]
            for row in connection.execute(
                text(
                    "SELECT id, due_date FROM purchase_installments "
                    "WHERE user_id = :user_id"
                ),
                {"user_id": user_id},
            ).mappings()
        }
        expense_due_date = connection.execute(
            text(
                "SELECT due_date FROM expenses "
                "WHERE user_id = :user_id AND purchase_installment_id = :installment_id"
            ),
            {"user_id": user_id, "installment_id": open_installment["id"]},
        ).scalar_one()
    assert rows[open_invoice["id"]]["closing_date"] == "2024-02-29"
    assert rows[open_invoice["id"]]["due_date"] == "2024-03-02"
    assert rows[closed_invoice["id"]]["closing_date"] == "2024-01-20"
    assert rows[closed_invoice["id"]]["due_date"] == "2024-02-05"
    assert rows[paid_invoice["id"]]["closing_date"] == "2024-03-20"
    assert rows[paid_invoice["id"]]["due_date"] == "2024-04-05"
    assert installment_dates[open_installment["id"]] == "2024-03-02"
    assert installment_dates[closed_installment["id"]] == "2024-02-05"
    assert installment_dates[paid_installment["id"]] == "2024-04-05"
    assert expense_due_date == "2024-03-02"

    repeated = client.patch(
        f"/api/cards/{card['id']}",
        headers={"X-CSRF-Token": csrf_token},
        json={"credit_limit_cents": 900000, "closing_day": 31, "due_day": 2},
    )
    assert repeated.status_code == 200
    history = client.get(f"/api/cards/{card['id']}/history")
    assert history.status_code == 200
    assert len(history.json) == 2
    assert history.json[0]["event_type"] == "updated"
    assert history.json[0]["credit_limit_cents"] == 900000
    assert history.json[0]["closing_day_policy"] == "on_close"
    assert history.json[0]["effective_at"].endswith("Z")


def test_card_panel_calculates_limit_and_lists_future_invoices(
    client, repository
):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(client, csrf_token, institution["id"], closing_day=31, due_day=5)
    configuration = client.get("/api/configuration").json
    category_id = next(
        category["id"]
        for category in configuration["categories"]
        if category["nature"] == "expense" and category["active"]
    )
    today = date.fromisoformat(configuration["preferences"]["current_date"])
    future_close = today + timedelta(days=35)
    future_due = today + timedelta(days=40)
    last_close = today + timedelta(days=65)
    last_due = today + timedelta(days=70)
    paid_close = today + timedelta(days=80)
    paid_due = today + timedelta(days=85)
    current_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        today.strftime("%Y-%m"),
        (today - timedelta(days=5)).isoformat(),
        today.isoformat(),
        total=200000,
    )
    future_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        competence_offset(today, 1),
        future_close.isoformat(),
        future_due.isoformat(),
        total=100000,
    )
    last_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        competence_offset(today, 2),
        last_close.isoformat(),
        last_due.isoformat(),
        total=96000,
    )
    paid_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        competence_offset(today, 3),
        paid_close.isoformat(),
        paid_due.isoformat(),
        status="paid",
        total=50000,
    )
    purchase = create_purchase(
        repository,
        user_id,
        card["id"],
        category_id,
        total_amount_cents=296000,
        installment_count=3,
    )
    create_installment(
        repository, user_id, card["id"], purchase["id"], current_invoice["id"],
        1, today.isoformat(), 100000,
    )
    create_installment(
        repository, user_id, card["id"], purchase["id"], future_invoice["id"],
        2, future_due.isoformat(), 100000,
    )
    create_installment(
        repository, user_id, card["id"], purchase["id"], last_invoice["id"],
        3, last_due.isoformat(), 96000,
    )
    paid_purchase = create_purchase(
        repository,
        user_id,
        card["id"],
        category_id,
        description="Compra já paga",
        total_amount_cents=50000,
        installment_count=1,
    )
    create_installment(
        repository, user_id, card["id"], paid_purchase["id"], paid_invoice["id"],
        1, paid_due.isoformat(), 50000, status="paid",
    )

    response = client.get(f"/api/cards/{card['id']}/panel")
    assert response.status_code == 200, response.json
    assert response.json["used_amount_cents"] == 296000
    assert response.json["available_amount_cents"] == 204000
    assert response.json["utilization_tenths_percent"] == 592
    assert response.json["launched_amount_cents"] == 346000
    assert response.json["billed_amount_cents"] == 100000
    assert response.json["pending_amount_cents"] == 100000
    assert response.json["to_charge_amount_cents"] == 196000
    assert response.json["current_invoice"]["id"] == current_invoice["id"]
    assert [row["id"] for row in response.json["future_invoices"]] == [
        future_invoice["id"],
        last_invoice["id"],
    ]
    assert "future_committed_amount_cents" not in response.json
    assert "future_installments" not in response.json
    assert len(response.json["purchases"]) == 1
    stage_competence = competence_offset(today, 1)
    monthly_panel = client.get(
        f"/api/cards/{card['id']}/panel?competence={stage_competence}"
    )
    assert monthly_panel.status_code == 200
    assert monthly_panel.json["billed_amount_cents"] == 0
    assert monthly_panel.json["pending_amount_cents"] == 0
    assert monthly_panel.json["to_charge_amount_cents"] == 100000
    assert client.get(
        f"/api/cards/{card['id']}/panel?competence=2026-13"
    ).status_code == 400
    expected_close = next_closing_date(today, card["closing_day"])
    assert response.json["next_closing_date"] == expected_close.isoformat()
    assert response.json["next_due_date"] == invoice_dates(
        expected_close.strftime("%Y-%m"), card["closing_day"], card["due_day"]
    )[1]


def test_inactive_card_preserves_history_and_database_blocks_new_purchases(
    client, repository
):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(client, csrf_token, institution["id"])
    configuration = client.get("/api/configuration").json
    category_id = next(
        category["id"]
        for category in configuration["categories"]
        if category["nature"] == "expense" and category["active"]
    )
    invoice = create_invoice(
        repository, user_id, card["id"], "2025-01", "2025-01-20", "2025-02-05"
    )
    create_purchase(repository, user_id, card["id"], category_id)

    deactivated = client.post(
        f"/api/cards/{card['id']}/deactivate",
        headers={"X-CSRF-Token": csrf_token},
        json={},
    )
    assert deactivated.status_code == 200
    assert deactivated.json["active"] == 0
    assert client.get(f"/api/cards/{card['id']}/history").status_code == 200
    panel = client.get(f"/api/cards/{card['id']}/panel")
    assert panel.status_code == 200
    assert panel.json["current_invoice"]["id"] == invoice["id"]

    with pytest.raises(IntegrityError, match="purchase_on_inactive_card"):
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO purchases (
                        user_id, card_id, description, purchase_date,
                        total_amount_cents, installment_count, category_id
                    ) VALUES (
                        :user_id, :card_id, 'Compra bloqueada', '2025-01-15',
                        10000, 1, :category_id
                    )
                    """
                ),
                {
                    "user_id": user_id,
                    "card_id": card["id"],
                    "category_id": category_id,
                },
            )

    reactivated = client.post(
        f"/api/cards/{card['id']}/activate",
        headers={"X-CSRF-Token": csrf_token},
        json={},
    )
    assert reactivated.status_code == 200
    assert reactivated.json["active"] == 1


def test_inactive_card_name_cannot_be_reactivated_while_name_is_taken(client):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    original = create_card(client, csrf_token, institution["id"])
    client.post(
        f"/api/cards/{original['id']}/deactivate",
        headers={"X-CSRF-Token": csrf_token},
        json={},
    )
    replacement = create_card(client, csrf_token, institution["id"])
    response = client.post(
        f"/api/cards/{original['id']}/activate",
        headers={"X-CSRF-Token": csrf_token},
        json={},
    )
    assert response.status_code == 400
    assert replacement["active"] == 1


def test_card_dates_follow_closing_and_due_day_rules():
    assert invoice_dates("2024-02", 31, 2) == ("2024-02-29", "2024-03-02")
    assert invoice_dates("2025-04", 31, 5) == ("2025-04-30", "2025-05-05")
    assert invoice_dates("2025-01", 20, 25) == ("2025-01-20", "2025-01-25")
    assert invoice_dates("2025-12", 31, 31) == ("2025-12-31", "2026-01-31")
    assert next_closing_date(date(2025, 2, 27), 31) == date(2025, 2, 28)
    assert next_closing_date(date(2025, 3, 1), 31) == date(2025, 3, 31)


def purchase_payload(category_id, **overrides):
    return {
        "description": "Compra de teste",
        "purchase_date": "2026-10-20",
        "total_amount_cents": 300000,
        "installment_count": 10,
        "category_id": category_id,
        "subcategory_id": None,
        "notes": None,
        **overrides,
    }


def active_expense_category(client):
    return next(
        category["id"]
        for category in client.get("/api/configuration").json["categories"]
        if category["nature"] == "expense" and category["active"]
    )


def post_purchase(client, csrf_token, card_id, payload):
    return client.post(
        f"/api/cards/{card_id}/purchases",
        headers={"X-CSRF-Token": csrf_token},
        json=payload,
    )


def test_ten_300_real_installments_create_expenses_and_invoice_competences(
    client,
):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client,
        csrf_token,
        institution["id"],
        closing_day=25,
        due_day=5,
    )
    category_id = active_expense_category(client)

    response = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(category_id),
    )
    assert response.status_code == 201, response.json
    purchase = response.json["purchase"]
    installments = response.json["installments"]
    assert purchase["total_amount_cents"] == 300000
    assert purchase["installment_count"] == 10
    assert [row["amount_cents"] for row in installments] == [30000] * 10
    assert [row["competence"] for row in installments] == [
        competence_offset(date(2026, 11, 1), index) for index in range(10)
    ]
    assert [row["due_date"] for row in installments] == [
        f"{competence[:4]}-{competence[5:]}-05"
        for competence in (
            competence_offset(date(2026, 11, 1), index) for index in range(10)
        )
    ]

    with db.engine.connect() as connection:
        expenses = connection.execute(
            text(
                """
                SELECT amount_cents, account_id, origin, purchase_installment_id
                FROM expenses
                WHERE user_id = :user_id AND origin = 'card'
                ORDER BY id
                """
            ),
            {"user_id": purchase["user_id"]},
        ).mappings().all()
    assert len(expenses) == 10
    assert sum(row["amount_cents"] for row in expenses) == 300000
    assert all(row["account_id"] is None for row in expenses)
    assert len({row["purchase_installment_id"] for row in expenses}) == 10

    listed_expenses = client.get("/api/expenses")
    assert listed_expenses.status_code == 200
    card_expenses = [
        item for item in listed_expenses.json["items"] if item["origin"] == "card"
    ]
    assert len(card_expenses) == 10
    assert all(item["account_name"] is None for item in card_expenses)


def test_f08_truncates_to_cents_and_distributes_remainder_to_first_installments(
    client,
):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    category_id = active_expense_category(client)

    too_many = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            total_amount_cents=50000,
            installment_count=49,
        ),
    )
    assert too_many.status_code == 400

    response = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            description="Compra com resíduo",
            purchase_date="2026-10-26",
            total_amount_cents=100000,
            installment_count=3,
        ),
    )
    assert response.status_code == 201, response.json
    installments = response.json["installments"]
    assert [row["amount_cents"] for row in installments] == [
        33334,
        33333,
        33333,
    ]
    assert sum(row["amount_cents"] for row in installments) == 100000
    assert [row["competence"] for row in installments] == [
        "2026-12",
        "2027-01",
        "2027-02",
    ]
    assert [row["due_date"] for row in installments] == [
        "2026-12-05",
        "2027-01-05",
        "2027-02-05",
    ]


def test_purchase_on_closing_day_follows_the_policy_configured_per_card(client):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    category_id = active_expense_category(client)
    after_close = create_card(
        client,
        csrf_token,
        institution["id"],
        name="Padrão após fechamento",
        closing_day=25,
        due_day=5,
    )
    on_close = create_card(
        client,
        csrf_token,
        institution["id"],
        name="Fecha no dia",
        closing_day=25,
        due_day=5,
        closing_day_policy="on_close",
    )
    assert after_close["closing_day_policy"] == "after_close"
    assert on_close["closing_day_policy"] == "on_close"

    after_result = post_purchase(
        client,
        csrf_token,
        after_close["id"],
        purchase_payload(
            category_id,
            purchase_date="2026-10-25",
            total_amount_cents=5000,
            installment_count=1,
        ),
    )
    on_result = post_purchase(
        client,
        csrf_token,
        on_close["id"],
        purchase_payload(
            category_id,
            purchase_date="2026-10-25",
            total_amount_cents=5000,
            installment_count=1,
        ),
    )
    assert after_result.status_code == 201, after_result.json
    assert on_result.status_code == 201, on_result.json
    assert after_result.json["installments"][0]["competence"] == "2026-12"
    assert on_result.json["installments"][0]["competence"] == "2026-11"
    assert len(on_result.json["installments"]) == 1
    assert on_result.json["installments"][0]["amount_cents"] == 5000
    assert client.get(f"/api/cards/{on_close['id']}/history").json[0][
        "closing_day_policy"
    ] == "on_close"


def test_invoice_query_detail_and_full_payment_do_not_duplicate_expenses(
    client,
):
    _, csrf_token = register(client)
    headers = {"X-CSRF-Token": csrf_token}
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    configuration = client.get("/api/configuration").json
    today = date.fromisoformat(configuration["preferences"]["current_date"])
    account_response = client.post(
        "/api/configuration/accounts",
        headers=headers,
        json={
            "name": "Conta de pagamento",
            "kind": "account",
            "institution": "Banco de testes",
            "opening_balance_cents": 200000,
            "opening_balance_date": today.isoformat(),
        },
    )
    assert account_response.status_code == 201, account_response.json
    account_id = account_response.json["id"]
    category_id = active_expense_category(client)
    purchase_response = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            purchase_date=(today - timedelta(days=100)).isoformat(),
            total_amount_cents=100000,
            installment_count=2,
        ),
    )
    assert purchase_response.status_code == 201, purchase_response.json
    first_installment = purchase_response.json["installments"][0]

    invoices_response = client.get(f"/api/cards/{card['id']}/invoices")
    assert invoices_response.status_code == 200
    invoice = next(
        row for row in invoices_response.json
        if row["id"] == first_installment["invoice_id"]
    )
    assert invoice["status"] in {"closed", "overdue"}
    detail_response = client.get(
        f"/api/cards/{card['id']}/invoices/{invoice['id']}"
    )
    assert detail_response.status_code == 200
    assert detail_response.json["invoice"]["total_amount_cents"] == sum(
        row["amount_cents"] for row in detail_response.json["installments"]
    )
    assert len(detail_response.json["installments"]) == 1
    expected_category = next(
        category["name"]
        for category in configuration["categories"]
        if category["id"] == category_id
    )
    assert detail_response.json["installments"][0]["category_name"] == expected_category
    assert detail_response.json["invoice"]["paid_amount_cents"] == 0
    assert detail_response.json["payments"] == []

    expenses_before = client.get("/api/expenses").json
    assert len([row for row in expenses_before["items"] if row["origin"] == "card"]) == 2
    balance_before = next(
        row["current_balance_cents"]
        for row in client.get("/api/configuration").json["accounts"]
        if row["id"] == account_id
    )
    payment_response = client.post(
        f"/api/cards/{card['id']}/invoices/{invoice['id']}/pay",
        headers=headers,
        json={"payment_date": today.isoformat(), "account_id": account_id},
    )
    assert payment_response.status_code == 200, payment_response.json
    assert payment_response.json["invoice"]["status"] == "paid"
    assert payment_response.json["invoice"]["payment_date"] == today.isoformat()
    assert payment_response.json["invoice"]["paid_amount_cents"] == first_installment["amount_cents"]
    assert payment_response.json["payments"] == [
        {
            "id": payment_response.json["payments"][0]["id"],
            "amount_cents": first_installment["amount_cents"],
            "payment_date": today.isoformat(),
            "reversed_at": None,
            "account_name": "Conta de pagamento",
        }
    ]
    assert payment_response.json["installments"][0]["status"] == "paid"
    assert payment_response.json["installments"][0]["paid_at"].startswith(
        today.isoformat()
    )

    expenses_after = client.get("/api/expenses").json
    assert len(expenses_after["items"]) == len(expenses_before["items"])
    assert expenses_after["total_amount_cents"] == expenses_before["total_amount_cents"]
    paid_expense = next(
        row for row in expenses_after["items"]
        if row["purchase_installment_id"] == first_installment["id"]
    )
    assert paid_expense["status"] == "paid"
    assert paid_expense["paid_date"] == today.isoformat()
    assert paid_expense["account_id"] == account_id
    balance_after = next(
        row["current_balance_cents"]
        for row in client.get("/api/configuration").json["accounts"]
        if row["id"] == account_id
    )
    assert balance_after == balance_before - first_installment["amount_cents"]
    assert client.post(
        f"/api/cards/{card['id']}/invoices/{invoice['id']}/pay",
        headers=headers,
        json={"payment_date": today.isoformat(), "account_id": account_id},
    ).status_code == 400
    panel = client.get(f"/api/cards/{card['id']}/panel").json
    assert panel["launched_amount_cents"] == 100000
    assert panel["billed_amount_cents"] == 100000
    assert panel["pending_amount_cents"] == 50000
    assert panel["to_charge_amount_cents"] == 0


def test_invoice_payment_rejects_open_invoice_and_foreign_card(client):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(client, csrf_token, institution["id"])
    category_id = active_expense_category(client)
    configuration = client.get("/api/configuration").json
    today = configuration["preferences"]["current_date"]
    purchase = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            purchase_date=today,
            total_amount_cents=10000,
            installment_count=1,
        ),
    )
    assert purchase.status_code == 201, purchase.json
    invoice_id = purchase.json["installments"][0]["invoice_id"]
    response = client.post(
        f"/api/cards/{card['id']}/invoices/{invoice_id}/pay",
        headers={"X-CSRF-Token": csrf_token},
        json={"payment_date": today, "account_id": 1},
    )
    assert response.status_code == 400
    assert "ainda não fechou" in response.json["error"]

    other_client = client.application.test_client()
    _, other_csrf = register(other_client, "outro-cartao@example.com")
    other_institution = create_institution(other_client, other_csrf)
    other_card = create_card(
        other_client, other_csrf, other_institution["id"]
    )
    assert other_client.get(
        f"/api/cards/{other_card['id']}/invoices/{invoice_id}"
    ).status_code == 404


def test_expense_month_filters_card_by_invoice_competence_without_duplicates(
    client,
):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    category_id = active_expense_category(client)
    created = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            purchase_date="2026-10-20",
            total_amount_cents=300000,
            installment_count=10,
        ),
    )
    assert created.status_code == 201, created.json
    installments = created.json["installments"]
    target = next(row for row in installments if row["installment_number"] == 2)
    month = target["competence"]
    assert month == "2026-12"
    response = client.get(
        f"/api/expenses?from={month}-01&to={month}-28"
    )
    assert response.status_code == 200, response.json
    target_rows = [
        row for row in response.json["items"]
        if row["purchase_id"] == created.json["purchase"]["id"]
    ]
    assert len(target_rows) == 1
    assert target_rows[0]["installment_number"] == 2
    assert target_rows[0]["installment_count"] == 10
    assert target_rows[0]["card_id"] == card["id"]
    assert target_rows[0]["source_description"] == "Compra de teste"
    with db.engine.connect() as connection:
        assert connection.execute(
            text(
                """
                SELECT COUNT(*) FROM expenses
                WHERE user_id = :user_id AND purchase_installment_id = :installment_id
                  AND deleted_at IS NULL
                """
            ),
            {
                "user_id": user_id,
                "installment_id": target["id"],
            },
        ).scalar_one() == 1


def test_over_limit_policy_requires_confirmation_or_blocks_purchase(client):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    category_id = active_expense_category(client)

    confirm_card = create_card(
        client,
        csrf_token,
        institution["id"],
        credit_limit_cents=10000,
        over_limit_policy="confirm",
    )
    initial = post_purchase(
        client,
        csrf_token,
        confirm_card["id"],
        purchase_payload(
            category_id, total_amount_cents=9000, installment_count=1
        ),
    )
    assert initial.status_code == 201
    exceeds = purchase_payload(
        category_id, total_amount_cents=2000, installment_count=1
    )
    warning = post_purchase(client, csrf_token, confirm_card["id"], exceeds)
    assert warning.status_code == 400
    assert "confirme" in warning.json["error"]
    confirmed = post_purchase(
        client,
        csrf_token,
        confirm_card["id"],
        {**exceeds, "over_limit_confirmed": True},
    )
    assert confirmed.status_code == 201, confirmed.json
    assert confirmed.json["purchase"]["total_amount_cents"] == 2000

    reject_card = create_card(
        client,
        csrf_token,
        institution["id"],
        name="Cartão com bloqueio",
        credit_limit_cents=10000,
        over_limit_policy="reject",
    )
    assert post_purchase(
        client,
        csrf_token,
        reject_card["id"],
        purchase_payload(
            category_id, total_amount_cents=9000, installment_count=1
        ),
    ).status_code == 201
    blocked = post_purchase(client, csrf_token, reject_card["id"], exceeds)
    assert blocked.status_code == 400
    assert "bloqueada" in blocked.json["error"]
    assert len(client.get(f"/api/cards/{reject_card['id']}/purchases").json) == 1


def test_purchase_creation_is_atomic_if_a_later_invoice_is_already_paid(
    client, repository
):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    category_id = active_expense_category(client)
    paid_invoice = create_invoice(
        repository,
        user_id,
        card["id"],
        "2026-12",
        "2026-11-25",
        "2026-12-05",
        status="paid",
        total=100,
    )

    response = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            total_amount_cents=3000,
            installment_count=3,
        ),
    )
    assert response.status_code == 400
    with db.engine.connect() as connection:
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM purchases "
                "WHERE user_id = :user_id AND card_id = :card_id"
            ),
            {"user_id": user_id, "card_id": card["id"]},
        ).scalar_one() == 0
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM purchase_installments "
                "WHERE user_id = :user_id AND card_id = :card_id"
            ),
            {"user_id": user_id, "card_id": card["id"]},
        ).scalar_one() == 0
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM expenses "
                "WHERE user_id = :user_id AND origin = 'card'"
            ),
            {"user_id": user_id},
        ).scalar_one() == 0
        assert connection.execute(
            text("SELECT total_amount_cents FROM invoices WHERE id = :invoice_id"),
            {"invoice_id": paid_invoice["id"]},
        ).scalar_one() == 100
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM invoices "
                "WHERE user_id = :user_id AND card_id = :card_id "
                "AND competence = '2026-11'"
            ),
            {"user_id": user_id, "card_id": card["id"]},
        ).scalar_one() == 0


def test_purchase_routes_are_scoped_to_the_authenticated_card_owner(client):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    purchase = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            active_expense_category(client),
            total_amount_cents=5000,
            installment_count=1,
        ),
    )
    assert purchase.status_code == 201, purchase.json

    other_client = client.application.test_client()
    _, other_token = register(other_client, "outro-cartao@example.com")
    headers = {"X-CSRF-Token": other_token}
    purchase_id = purchase.json["purchase"]["id"]
    assert other_client.get(
        f"/api/cards/{card['id']}/purchases"
    ).status_code == 404
    assert other_client.post(
        f"/api/cards/{card['id']}/purchases",
        headers=headers,
        json=purchase_payload(
            active_expense_category(other_client),
            total_amount_cents=5000,
            installment_count=1,
        ),
    ).status_code == 404
    assert other_client.patch(
        f"/api/cards/{card['id']}/purchases/{purchase_id}",
        headers=headers,
        json={"description": "Acesso indevido"},
    ).status_code == 404
    assert other_client.post(
        f"/api/cards/{card['id']}/purchases/{purchase_id}/cancel",
        headers=headers,
        json={"confirmed": True},
    ).status_code == 404
    assert client.get(f"/api/cards/{card['id']}/purchases").json[0][
        "user_id"
    ] == user_id


def test_edit_and_cancel_change_only_unpaid_installments(client, repository):
    user_id, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    category_id = active_expense_category(client)
    configuration = client.get("/api/configuration").json
    account_response = client.post(
        "/api/configuration/accounts",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Conta de quitação",
            "kind": "account",
            "institution": "Banco de testes",
            "opening_balance_cents": 0,
            "opening_balance_date": configuration["preferences"]["current_date"],
        },
    )
    assert account_response.status_code == 201, account_response.json
    account_id = account_response.json["id"]
    created = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            category_id,
            total_amount_cents=100000,
            installment_count=3,
        ),
    )
    assert created.status_code == 201, created.json
    purchase_id = created.json["purchase"]["id"]
    paid_installment = created.json["installments"][0]
    with db.engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE purchase_installments
                SET status = 'paid', paid_at = '2026-11-06T00:00:00Z'
                WHERE id = :installment_id AND user_id = :user_id
                """
            ),
            {"installment_id": paid_installment["id"], "user_id": user_id},
        )
        connection.execute(
            text(
                "UPDATE invoices SET status = 'paid' "
                "WHERE id = :invoice_id AND user_id = :user_id"
            ),
            {"invoice_id": paid_installment["invoice_id"], "user_id": user_id},
        )
        connection.execute(
            text(
                """
                UPDATE expenses
                SET status = 'paid', paid_date = '2026-11-06',
                    account_id = :account_id
                WHERE user_id = :user_id AND purchase_installment_id = :installment_id
                """
            ),
            {
                "account_id": account_id,
                "user_id": user_id,
                "installment_id": paid_installment["id"],
            },
        )

    updated = client.patch(
        f"/api/cards/{card['id']}/purchases/{purchase_id}",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "description": "Compra ajustada",
            "purchase_date": "2026-11-01",
            "total_amount_cents": 150000,
            "installment_count": 4,
        },
    )
    assert updated.status_code == 200, updated.json
    installments = updated.json["installments"]
    paid_after_edit = next(row for row in installments if row["status"] == "paid")
    unpaid_after_edit = [row for row in installments if row["status"] != "paid"]
    assert paid_after_edit["id"] == paid_installment["id"]
    assert paid_after_edit["amount_cents"] == 33334
    assert paid_after_edit["invoice_id"] == paid_installment["invoice_id"]
    assert len(unpaid_after_edit) == 3
    assert sum(row["amount_cents"] for row in unpaid_after_edit) == 116666
    assert [row["amount_cents"] for row in unpaid_after_edit] == [
        38889,
        38889,
        38888,
    ]
    assert updated.json["purchase"]["total_amount_cents"] == 150000
    assert paid_after_edit["due_date"] == paid_installment["due_date"]
    assert client.get(f"/api/cards/{card['id']}/panel").json[
        "used_amount_cents"
    ] == 116666

    below_paid = client.patch(
        f"/api/cards/{card['id']}/purchases/{purchase_id}",
        headers={"X-CSRF-Token": csrf_token},
        json={"total_amount_cents": 10000},
    )
    assert below_paid.status_code == 400
    assert client.get(f"/api/cards/{card['id']}/purchases").json[0][
        "total_amount_cents"
    ] == 150000

    cancelled = client.post(
        f"/api/cards/{card['id']}/purchases/{purchase_id}/cancel",
        headers={"X-CSRF-Token": csrf_token},
        json={"confirmed": True},
    )
    assert cancelled.status_code == 200, cancelled.json
    assert cancelled.json["purchase"]["cancelled_at"]
    assert [row["id"] for row in cancelled.json["installments"]] == [
        paid_installment["id"]
    ]
    listed = client.get(f"/api/cards/{card['id']}/purchases").json[0]
    assert listed["paid_installment_count"] == 1
    assert listed["unpaid_installment_count"] == 0
    assert listed["can_change_schedule"] is False
    assert client.get(f"/api/cards/{card['id']}/panel").json[
        "used_amount_cents"
    ] == 0
    with db.engine.connect() as connection:
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM expenses "
                "WHERE user_id = :user_id AND origin = 'card' "
                "AND status != 'paid'"
            ),
            {"user_id": user_id},
        ).scalar_one() == 0
        assert connection.execute(
            text(
                "SELECT COUNT(*) FROM audit_events "
                "WHERE user_id = :user_id "
                "AND entity_type = 'purchase_installments' AND action = 'delete'"
            ),
            {"user_id": user_id},
        ).scalar_one() >= 2


def test_cancel_purchase_without_paid_installments_removes_it_from_limit_and_expenses(
    client,
):
    _, csrf_token = register(client)
    institution = create_institution(client, csrf_token)
    card = create_card(
        client, csrf_token, institution["id"], closing_day=25, due_day=5
    )
    created = post_purchase(
        client,
        csrf_token,
        card["id"],
        purchase_payload(
            active_expense_category(client),
            total_amount_cents=30000,
            installment_count=3,
        ),
    )
    assert created.status_code == 201, created.json
    assert client.get(f"/api/cards/{card['id']}/panel").json[
        "used_amount_cents"
    ] == 30000

    cancelled = client.post(
        f"/api/cards/{card['id']}/purchases/{created.json['purchase']['id']}/cancel",
        headers={"X-CSRF-Token": csrf_token},
        json={"confirmed": True},
    )
    assert cancelled.status_code == 200, cancelled.json
    assert cancelled.json["purchase"]["cancelled_at"]
    assert cancelled.json["installments"] == []
    assert client.get(f"/api/cards/{card['id']}/panel").json[
        "used_amount_cents"
    ] == 0
    expenses = client.get("/api/expenses").json["items"]
    assert not [item for item in expenses if item["origin"] == "card"]
