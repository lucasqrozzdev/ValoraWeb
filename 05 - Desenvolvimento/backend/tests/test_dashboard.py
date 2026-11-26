from datetime import date

from app import db
from app.dashboard import dashboard_service
from app.repositories import FinancialRepository


REFERENCE_DATE = date(2026, 12, 15)


def register(client, email="dashboard@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Pessoa Dashboard",
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"]


def add(repo, entity, user_id, **values):
    return repo.create(entity, user_id, values)


def add_income(repo, user_id, account_id, category_id, origin_id, *,
               description, amount_cents, expected_date, status, received_date=None):
    return add(
        repo,
        "incomes",
        user_id,
        description=description,
        amount_cents=amount_cents,
        expected_date=expected_date,
        received_date=received_date,
        competence=expected_date[:7],
        category_id=category_id,
        origin_id=origin_id,
        account_id=account_id,
        status=status,
        recurrence_id=None,
        notes=None,
    )


def add_expense(
    repo,
    user_id,
    account_id,
    category_id,
    payment_method_id,
    *,
    description,
    amount_cents,
    transaction_date,
    due_date,
    status,
    origin="manual",
    paid_date=None,
    purchase_installment_id=None,
    debt_installment_id=None,
):
    return add(
        repo,
        "expenses",
        user_id,
        description=description,
        amount_cents=amount_cents,
        transaction_date=transaction_date,
        due_date=due_date,
        paid_date=paid_date,
        competence=due_date[:7],
        category_id=category_id,
        subcategory_id=None,
        expense_type="variable",
        payment_method_id=payment_method_id,
        account_id=(
            account_id if origin == "manual" or status == "paid" else None
        ),
        status=status,
        origin=origin,
        purchase_installment_id=purchase_installment_id,
        debt_installment_id=debt_installment_id,
        recurrence_id=None,
        notes=None,
    )


def reference_scenario(repo, user_id):
    income_category = add(
        repo, "categories", user_id, name="Receitas do cenário", nature="income"
    )
    expense_category = add(
        repo, "categories", user_id, name="Despesas do cenário", nature="expense"
    )
    origin = add(repo, "income_origins", user_id, name="Trabalho")
    pending_income_category = add(
        repo, "categories", user_id, name="Receitas previstas do cenário", nature="income"
    )
    pending_income_origin = add(
        repo, "income_origins", user_id, name="Serviços do cenário"
    )
    cash_method = add(
        repo, "payment_methods", user_id, name="Dinheiro cenário", is_credit_card=0
    )
    card_method = add(
        repo, "payment_methods", user_id, name="Cartão cenário", is_credit_card=1
    )
    investment_type = add(
        repo, "investment_types", user_id, name="Renda fixa cenário"
    )
    institution = add(repo, "institutions", user_id, name="Banco cenário")
    account = add(
        repo,
        "accounts",
        user_id,
        name="Conta Corrente",
        kind="account",
        institution="Banco cenário",
        opening_balance_cents=200000,
        opening_balance_date="2026-12-01",
    )

    add_income(
        repo, user_id, account["id"], income_category["id"], origin["id"],
        description="Salário", amount_cents=350000, expected_date="2026-12-05",
        received_date="2026-12-05", status="received",
    )
    add_income(
        repo, user_id, account["id"], income_category["id"], origin["id"],
        description="Freelance", amount_cents=80000, expected_date="2026-12-12",
        received_date="2026-12-12", status="received",
    )
    add_income(
        repo, user_id, account["id"], pending_income_category["id"], pending_income_origin["id"],
        description="Serviço extra", amount_cents=40000, expected_date="2026-12-28",
        status="pending",
    )
    add_income(
        repo, user_id, account["id"], income_category["id"], origin["id"],
        description="Receita outubro", amount_cents=410000,
        expected_date="2026-10-10", received_date="2026-10-10", status="received",
    )
    add_income(
        repo, user_id, account["id"], income_category["id"], origin["id"],
        description="Receita novembro", amount_cents=450000,
        expected_date="2026-11-10", received_date="2026-11-10", status="received",
    )

    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Aluguel", amount_cents=110000, transaction_date="2026-12-01",
        due_date="2026-12-06", paid_date="2026-12-06", status="paid",
    )
    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Supermercado", amount_cents=65000, transaction_date="2026-12-08",
        due_date="2026-12-08", paid_date="2026-12-08", status="paid",
    )
    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Energia", amount_cents=18000, transaction_date="2026-12-01",
        due_date="2026-12-20", status="pending",
    )
    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Academia", amount_cents=9000, transaction_date="2026-12-01",
        due_date="2026-12-10", status="overdue",
    )
    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Despesa outubro", amount_cents=220000,
        transaction_date="2026-10-01", due_date="2026-10-10",
        paid_date="2026-10-10", status="paid",
    )
    add_expense(
        repo, user_id, account["id"], expense_category["id"], cash_method["id"],
        description="Despesa novembro", amount_cents=235000,
        transaction_date="2026-11-01", due_date="2026-11-10",
        paid_date="2026-11-10", status="paid",
    )

    card = add(
        repo,
        "cards",
        user_id,
        name="Cartão Principal",
        institution="Banco cenário",
        credit_limit_cents=500000,
        closing_day=25,
        due_day=5,
        closing_day_policy="after_close",
        over_limit_policy="confirm",
    )
    paid_invoice = add(
        repo,
        "invoices",
        user_id,
        card_id=card["id"],
        competence="2026-12",
        closing_date="2026-11-25",
        due_date="2026-12-05",
        total_amount_cents=54000,
        status="paid",
    )
    future_invoice = add(
        repo,
        "invoices",
        user_id,
        card_id=card["id"],
        competence="2027-01",
        closing_date="2026-12-25",
        due_date="2027-01-05",
        total_amount_cents=36000,
        status="open",
    )
    purchase_specs = (
        ("Notebook", "2026-10-20", 300000, 10, 30000),
        ("Roupas", "2026-11-20", 30000, 3, 10000),
        ("Restaurante", "2026-11-10", 14000, 1, 14000),
    )
    for description, purchase_date, total, count, installment_amount in purchase_specs:
        purchase = add(
            repo,
            "purchases",
            user_id,
            card_id=card["id"],
            description=description,
            purchase_date=purchase_date,
            total_amount_cents=total,
            installment_count=count,
            category_id=expense_category["id"],
            subcategory_id=None,
            notes=None,
        )
        installment = add(
            repo,
            "purchase_installments",
            user_id,
            card_id=card["id"],
            purchase_id=purchase["id"],
            invoice_id=paid_invoice["id"],
            installment_number=1,
            due_date="2026-12-05",
            amount_cents=installment_amount,
            status="paid",
            paid_at="2026-12-05T10:00:00Z",
        )
        add_expense(
            repo, user_id, account["id"], expense_category["id"], card_method["id"],
            description=description, amount_cents=installment_amount,
            transaction_date=purchase_date, due_date="2026-12-05",
            paid_date="2026-12-05", status="paid", origin="card",
            purchase_installment_id=installment["id"],
        )
    future_purchase = add(
        repo,
        "purchases",
        user_id,
        card_id=card["id"],
        description="Compras D",
        purchase_date="2026-12-10",
        total_amount_cents=36000,
        installment_count=1,
        category_id=expense_category["id"],
        subcategory_id=None,
        notes=None,
    )
    add(
        repo,
        "purchase_installments",
        user_id,
        card_id=card["id"],
        purchase_id=future_purchase["id"],
        invoice_id=future_invoice["id"],
        installment_number=1,
        due_date="2027-01-05",
        amount_cents=36000,
        status="billed",
        paid_at=None,
    )
    add(
        repo,
        "invoice_payments",
        user_id,
        invoice_id=paid_invoice["id"],
        account_id=account["id"],
        amount_cents=54000,
        payment_date="2026-12-05",
    )

    investment = add(
        repo,
        "investments",
        user_id,
        type_id=investment_type["id"],
        institution_id=institution["id"],
        description="CDB",
        opening_balance_cents=500000,
    )
    add(
        repo,
        "investment_movements",
        user_id,
        investment_id=investment["id"],
        movement_type="deposit",
        movement_date="2026-12-10",
        amount_cents=50000,
        account_id=account["id"],
        notes=None,
    )
    add(
        repo,
        "investment_movements",
        user_id,
        investment_id=investment["id"],
        movement_type="earnings",
        movement_date="2026-12-14",
        amount_cents=4500,
        account_id=None,
        notes=None,
    )

    debt = add(
        repo,
        "debts",
        user_id,
        name="Empréstimo",
        creditor="Banco cenário",
        original_amount_cents=660000,
        installment_amount_cents=55000,
        installment_count=12,
        opening_paid_installment_count=5,
        due_day=28,
        status="active",
    )
    for number in range(6, 13):
        month_index = 2026 * 12 + 11 + number - 6
        year, month_zero = divmod(month_index, 12)
        due_month = month_zero + 1
        due_date = f"{year:04d}-{due_month:02d}-28"
        installment = add(
            repo,
            "debt_installments",
            user_id,
            debt_id=debt["id"],
            installment_number=number,
            due_date=due_date,
            amount_cents=55000,
            paid_date=None,
            account_id=None,
            status="pending",
        )
        add_expense(
            repo,
            user_id,
            account["id"],
            expense_category["id"],
            cash_method["id"],
            description=f"Empréstimo ({number}/12)",
            amount_cents=55000,
            transaction_date=due_date,
            due_date=due_date,
            status="pending",
            origin="debt",
            debt_installment_id=installment["id"],
        )

    return account


def test_reference_scenario_reproduces_balance_and_realized_result(
    client, repository, monkeypatch
):
    monkeypatch.setattr(
        dashboard_service, "_today", lambda _user_id: REFERENCE_DATE
    )
    user_id = register(client)
    reference_scenario(repository, user_id)

    response = client.get(
        "/api/dashboard?from=2026-12-01&to=2026-12-31"
    )

    assert response.status_code == 200
    data = response.json
    summary = data["summary"]
    assert summary["current_balance_cents"] == 351000
    assert summary["opening_balance_cents"] == 0
    assert summary["period_balance_cents"] == 351000
    assert summary["projected_period_balance_cents"] == 309000
    assert summary["received_income_cents"] == 430000
    assert summary["pending_income_cents"] == 40000
    assert summary["pending_income_count"] == 1
    assert summary["paid_expense_cents"] == 229000
    assert summary["pending_expense_cents"] == 73000
    assert summary["pending_expense_count"] == 2
    assert summary["overdue_expense_cents"] == 9000
    assert summary["overdue_expense_count"] == 1
    assert summary["realized_result_cents"] == 201000
    assert summary["projected_result_cents"] == 159000
    assert summary["projected_balance_cents"] == 309000
    assert summary["savings_rate_basis_points"] == 4674
    assert summary["committed_rate_basis_points"] == 6617
    assert summary["portfolio_balance_cents"] == 554500
    assert summary["invested_principal_cents"] == 550000
    assert summary["total_debt_cents"] == 660000
    assert summary["debt_balance_cents"] == 385000
    assert summary["total_invoice_cents"] == 54000
    assert summary["remaining_debt_installment_count"] == 7
    assert summary["debt_installments_progress_basis_points"] == 4167
    assert summary["month_comparison"]["previous_month"] == "2026-11"
    assert summary["month_comparison"]["received_income_change_basis_points"] == -444
    assert summary["month_comparison"]["paid_expense_change_basis_points"] == -255
    assert summary["month_comparison"]["invoice_total_change_basis_points"] is None
    assert sum(
        item["amount_cents"] for item in data["charts"]["expenses_by_category"]
    ) == summary["total_expense_cents"]
    assert sum(
        item["amount_cents"] for item in data["charts"]["expenses_by_type"]
    ) == summary["total_expense_cents"]
    assert {
        item["category_name"]: (
            item["amount_cents"],
            item["share_basis_points"],
        )
        for item in data["charts"]["incomes_by_category"]
    } == {
        "Receitas do cenário": (430000, 9149),
        "Receitas previstas do cenário": (40000, 851),
    }
    assert {
        item["origin_name"]: item["amount_cents"]
        for item in data["charts"]["incomes_by_origin"]
    } == {
        "Trabalho": 430000,
        "Serviços do cenário": 40000,
    }
    assert sum(
        item["income_cents"] for item in data["charts"]["daily_activity"]
    ) == summary["received_income_cents"]
    assert sum(
        item["expense_cents"] for item in data["charts"]["daily_activity"]
    ) == summary["paid_expense_cents"]
    assert len(data["charts"]["daily_activity"]) == 31
    assert data["accounts"][0]["current_balance_cents"] == 351000
    assert data["accounts"][0]["received_income_cents"] == 430000
    assert data["accounts"][0]["paid_expense_cents"] == 229000
    assert data["period"]["label"] == "01/12/2026 a 31/12/2026"
    assert data["goals"] == []
    assert data["upcoming_items"][0]["description"] == "Academia"
    assert data["upcoming_items"][0]["overdue"] is True
    assert any(item["type"] == "debt_installment" for item in data["upcoming_items"])
    assert any(item["type"] == "invoice" for item in data["upcoming_items"])

    october = client.get("/api/dashboard?month=2026-10").json["charts"]
    assert sum(item["amount_cents"] for item in october["incomes_by_category"]) == 410000
    assert sum(item["amount_cents"] for item in october["incomes_by_origin"]) == 410000


def test_three_month_averages_and_zero_income_percentages(
    client, repository, monkeypatch
):
    monkeypatch.setattr(
        dashboard_service, "_today", lambda _user_id: REFERENCE_DATE
    )
    user_id = register(client)
    reference_scenario(repository, user_id)

    response = client.get(
        "/api/dashboard?from=2026-10-01&to=2026-12-31"
    )

    assert response.status_code == 200
    summary = response.json["summary"]
    assert summary["average_monthly_income_cents"] == 430000
    assert summary["average_monthly_expense_cents"] == 228000

    empty_response = client.get(
        "/api/dashboard?from=2026-09-01&to=2026-09-30"
    )
    assert empty_response.status_code == 200
    assert empty_response.json["summary"]["savings_rate_basis_points"] is None
    assert empty_response.json["summary"]["committed_rate_basis_points"] is None


def test_period_validation_default_month_and_user_isolation(
    client, repository, app, monkeypatch
):
    monkeypatch.setattr(
        dashboard_service, "_today", lambda _user_id: REFERENCE_DATE
    )
    user_id = register(client)
    reference_scenario(repository, user_id)

    default_period = client.get("/api/dashboard")
    assert default_period.status_code == 200
    assert default_period.json["period"]["from_date"] == "2026-12-01"
    assert default_period.json["period"]["to_date"] == "2026-12-31"

    selected_month = client.get("/api/dashboard?month=2026-12")
    assert selected_month.status_code == 200
    assert selected_month.json["period"] == default_period.json["period"]

    invalid_month = client.get("/api/dashboard?month=2026-13")
    assert invalid_month.status_code == 400
    conflicting_period = client.get(
        "/api/dashboard?month=2026-12&from=2026-12-01&to=2026-12-31"
    )
    assert conflicting_period.status_code == 400

    invalid = client.get(
        "/api/dashboard?from=2026-02-30&to=2026-03-01"
    )
    assert invalid.status_code == 400
    reversed_period = client.get(
        "/api/dashboard?from=2026-12-31&to=2026-12-01"
    )
    assert reversed_period.status_code == 400
    future_period = client.get(
        "/api/dashboard?from=2040-01-01&to=2040-02-29"
    )
    assert future_period.status_code == 200
    assert [item["month"] for item in future_period.json["charts"]["monthly"]] == [
        "2040-01", "2040-02",
    ]

    another_client = app.test_client()
    register(another_client, "outra-pessoa@example.com")
    another_user = another_client.get(
        "/api/dashboard?from=2026-12-01&to=2026-12-31"
    )
    assert another_user.status_code == 200
    assert another_user.json["summary"]["received_income_cents"] == 0
    assert another_user.json["summary"]["current_balance_cents"] == 0
    assert another_user.json["summary"]["total_invoice_cents"] == 0
    assert another_user.json["accounts"] == []


def test_dashboard_reflects_a_payment_on_the_next_request(
    client, repository, monkeypatch
):
    monkeypatch.setattr(
        dashboard_service, "_today", lambda _user_id: REFERENCE_DATE
    )
    user_id = register(client)
    reference_scenario(repository, user_id)
    first = client.get(
        "/api/dashboard?from=2026-12-01&to=2026-12-31"
    )
    assert first.json["summary"]["overdue_expense_cents"] == 9000

    with db.engine.begin() as connection:
        connection.exec_driver_sql(
            """
            UPDATE expenses
            SET status = 'paid', paid_date = '2026-12-15'
            WHERE user_id = ? AND description = 'Academia'
            """,
            (user_id,),
        )

    refreshed = client.get(
        "/api/dashboard?from=2026-12-01&to=2026-12-31"
    )
    assert refreshed.json["summary"]["overdue_expense_cents"] == 0
    assert refreshed.json["summary"]["paid_expense_cents"] == 238000
    assert refreshed.json["summary"]["current_balance_cents"] == 342000
