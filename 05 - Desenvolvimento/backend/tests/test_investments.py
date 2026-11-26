def register(client, email="investimentos@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Pessoa Investidora",
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"], response.json["csrf_token"]


def setup_investment(client, csrf_token, opening_balance_cents=500000):
    headers = {"X-CSRF-Token": csrf_token}
    configuration = client.get("/api/configuration").json
    today = configuration["preferences"]["current_date"]
    institution_response = client.post(
        "/api/configuration/institutions",
        headers=headers,
        json={"name": "Banco de teste"},
    )
    assert institution_response.status_code == 201, institution_response.json
    account_response = client.post(
        "/api/configuration/accounts",
        headers=headers,
        json={
            "name": "Conta de testes",
            "kind": "account",
            "opening_balance_cents": 1000000,
            "opening_balance_date": today,
        },
    )
    assert account_response.status_code == 201, account_response.json
    investment_response = client.post(
        "/api/investments",
        headers=headers,
        json={
            "description": "CDB liquidez diária",
            "type_id": configuration["investment_types"][0]["id"],
            "institution_id": institution_response.json["id"],
            "opening_balance_cents": opening_balance_cents,
        },
    )
    assert investment_response.status_code == 201, investment_response.json
    return {
        "headers": headers,
        "today": today,
        "account": account_response.json,
        "investment": investment_response.json,
    }


def current_balance(client, account_id):
    accounts = client.get("/api/configuration").json["accounts"]
    return next(account["current_balance_cents"] for account in accounts if account["id"] == account_id)


def test_investment_movements_update_position_and_only_cash_movements_change_account(client):
    _, csrf_token = register(client)
    finances = setup_investment(client, csrf_token)
    investment_id = finances["investment"]["id"]
    account_id = finances["account"]["id"]
    headers = finances["headers"]
    initial_balance = current_balance(client, account_id)

    deposit = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "deposit",
            "movement_date": finances["today"],
            "amount_cents": 50000,
            "account_id": account_id,
            "notes": None,
        },
    )
    assert deposit.status_code == 201, deposit.json
    earnings = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "earnings",
            "movement_date": finances["today"],
            "amount_cents": 4500,
            "account_id": None,
            "notes": None,
        },
    )
    assert earnings.status_code == 201, earnings.json

    portfolio = client.get("/api/investments").json
    assert portfolio["total_position_cents"] == 554500
    assert portfolio["groups_by_type"][0]["position_cents"] == 554500
    investment = portfolio["items"][0]
    assert investment["deposits_cents"] == 50000
    assert investment["withdrawals_cents"] == 0
    assert investment["earnings_cents"] == 4500
    assert sum(item["position_cents"] for item in portfolio["groups_by_type"]) == 554500
    assert sum(
        item["position_cents"] for item in portfolio["groups_by_institution"]
    ) == 554500
    assert current_balance(client, account_id) == initial_balance - 50000
    assert client.get("/api/expenses").json["items"] == []
    assert client.get("/api/incomes").json["items"] == []

    withdrawal = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "withdrawal",
            "movement_date": finances["today"],
            "amount_cents": 10000,
            "account_id": account_id,
            "notes": None,
        },
    )
    assert withdrawal.status_code == 201, withdrawal.json
    assert current_balance(client, account_id) == initial_balance - 40000
    assert client.get("/api/investments").json["total_position_cents"] == 544500
    assert client.get("/api/incomes").json["items"] == []
    assert client.get("/api/expenses").json["items"] == []

    excessive = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "withdrawal",
            "movement_date": finances["today"],
            "amount_cents": 600000,
            "account_id": account_id,
            "notes": None,
        },
    )
    assert excessive.status_code == 400
    assert client.get("/api/investments").json["total_position_cents"] == 544500


def test_editing_and_deleting_movement_recalculate_position_and_account(client):
    _, csrf_token = register(client)
    finances = setup_investment(
        client, csrf_token, opening_balance_cents=0
    )
    headers = finances["headers"]
    investment_id = finances["investment"]["id"]
    account_id = finances["account"]["id"]
    movement = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "deposit",
            "movement_date": finances["today"],
            "amount_cents": 5000,
            "account_id": account_id,
            "notes": None,
        },
    )
    assert movement.status_code == 201, movement.json

    edited = client.patch(
        f"/api/investments/{investment_id}/movements/{movement.json['id']}",
        headers=headers,
        json={"amount_cents": 6000},
    )
    assert edited.status_code == 200, edited.json
    assert client.get("/api/investments").json["total_position_cents"] == 6000
    assert current_balance(client, account_id) == 994000

    withdrawal = client.post(
        f"/api/investments/{investment_id}/movements",
        headers=headers,
        json={
            "movement_type": "withdrawal",
            "movement_date": finances["today"],
            "amount_cents": 6000,
            "account_id": account_id,
            "notes": None,
        },
    )
    assert withdrawal.status_code == 201, withdrawal.json
    invalid_edit = client.patch(
        f"/api/investments/{investment_id}/movements/{movement.json['id']}",
        headers=headers,
        json={"amount_cents": 5000},
    )
    assert invalid_edit.status_code == 400
    assert client.get("/api/investments").json["total_position_cents"] == 0

    deleted = client.delete(
        f"/api/investments/{investment_id}/movements/{withdrawal.json['id']}",
        headers=headers,
        json={"confirmed": True},
    )
    assert deleted.status_code == 200, deleted.json
    assert client.get("/api/investments").json["total_position_cents"] == 6000
    assert current_balance(client, account_id) == 994000
    deleted_deposit = client.delete(
        f"/api/investments/{investment_id}/movements/{movement.json['id']}",
        headers=headers,
        json={"confirmed": True},
    )
    assert deleted_deposit.status_code == 200
    assert client.get("/api/investments").json["total_position_cents"] == 0
    assert current_balance(client, account_id) == 1000000


def test_investments_and_movements_are_scoped_to_the_authenticated_user(client):
    user_id, csrf_token = register(client)
    finances = setup_investment(client, csrf_token)
    other_client = client.application.test_client()
    _, other_csrf = register(other_client, "outra@example.com")

    assert other_client.get("/api/investments").json["items"] == []
    response = other_client.patch(
        f"/api/investments/{finances['investment']['id']}/movements/1",
        headers={"X-CSRF-Token": other_csrf},
        json={"amount_cents": 2000},
    )
    assert response.status_code == 404
    assert user_id == finances["investment"]["user_id"]


def test_investment_opening_balance_is_optional(client):
    _, csrf_token = register(client)
    headers = {"X-CSRF-Token": csrf_token}
    configuration = client.get("/api/configuration").json
    institution = client.post(
        "/api/configuration/institutions",
        headers=headers,
        json={"name": "Instituição sem saldo"},
    )
    response = client.post(
        "/api/investments",
        headers=headers,
        json={
            "description": "Investimento novo",
            "type_id": configuration["investment_types"][0]["id"],
            "institution_id": institution.json["id"],
        },
    )
    assert response.status_code == 201, response.json
    assert response.json["opening_balance_cents"] == 0


def test_investment_amounts_reject_values_over_limit(client):
    _, csrf_token = register(client, "limite-investimento@example.com")
    finances = setup_investment(client, csrf_token)
    headers = finances["headers"]
    investment = finances["investment"]

    oversized_opening = client.post(
        "/api/investments",
        headers=headers,
        json={
            "description": "Saldo acima do limite",
            "type_id": investment["type_id"],
            "institution_id": investment["institution_id"],
            "opening_balance_cents": 100_000_000_000,
        },
    )
    oversized_movement = client.post(
        f"/api/investments/{investment['id']}/movements",
        headers=headers,
        json={
            "movement_type": "deposit",
            "movement_date": finances["today"],
            "amount_cents": 100_000_000_000,
            "account_id": finances["account"]["id"],
            "notes": None,
        },
    )

    assert oversized_opening.status_code == 400
    assert oversized_movement.status_code == 400
    assert "999.999.999,99" in oversized_opening.json["error"]
    assert "999.999.999,99" in oversized_movement.json["error"]
