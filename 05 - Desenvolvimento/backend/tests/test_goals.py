from datetime import date

import pytest
from sqlalchemy import text

from app import db
from app.goals.service import GoalService, calculate_progress


def register(client, email):
    response = client.post(
        "/api/auth/register",
        json={
            "name": email.split("@")[0],
            "email": email,
            "password": "Financeiro8",
            "confirmation": "Financeiro8",
            "accepted_terms": True,
        },
    )
    assert response.status_code == 201
    return response.json["user"]["id"], response.json["csrf_token"]


def goal_payload(**overrides):
    return {
        "name": "Reserva de viagem",
        "category": "Viagem",
        "target_amount_cents": 1_200_000,
        "accumulated_amount_cents": 300_000,
        "deadline": "2027-11-30",
        "notes": "Férias",
        **overrides,
    }


def test_f13_reference_amounts_and_months():
    result = calculate_progress(
        {
            "target_amount_cents": 1_200_000,
            "accumulated_amount_cents": 300_000,
            "deadline": "2027-11-30",
        },
        date(2026, 12, 15),
    )

    assert result["remaining_cents"] == 900_000
    assert result["progress_basis_points"] == 2_500
    assert result["months_remaining"] == 11
    assert result["monthly_contribution_cents"] == 81_819
    assert result["status"] == "in_progress"


def test_goal_status_prioritizes_achieved_and_zeros_contribution_when_expired():
    achieved_exact = calculate_progress(
        {
            "target_amount_cents": 100_000,
            "accumulated_amount_cents": 100_000,
            "deadline": "2026-01-31",
        },
        date(2026, 12, 1),
    )
    achieved = calculate_progress(
        {
            "target_amount_cents": 100_000,
            "accumulated_amount_cents": 120_000,
            "deadline": "2026-01-31",
        },
        date(2026, 12, 1),
    )
    expired = calculate_progress(
        {
            "target_amount_cents": 100_000,
            "accumulated_amount_cents": 40_000,
            "deadline": "2026-11-30",
        },
        date(2026, 12, 1),
    )

    assert achieved_exact["status"] == "achieved"
    assert achieved_exact["progress_basis_points"] == 10_000
    assert achieved["status"] == "achieved"
    assert achieved["remaining_cents"] == 0
    assert achieved["progress_basis_points"] == 10_000
    assert achieved["monthly_contribution_cents"] == 0
    assert expired["status"] == "expired"
    assert expired["months_remaining"] == 0
    assert expired["monthly_contribution_cents"] == 0


def test_goal_creation_update_delete_and_user_isolation(client, monkeypatch):
    monkeypatch.setattr(
        GoalService, "_today", lambda _self, _user_id: date(2026, 12, 15)
    )
    owner_id, csrf_token = register(client, "meta@example.com")
    headers = {"X-CSRF-Token": csrf_token}
    preferences = client.get("/api/configuration").json["preferences"]
    account_response = client.post(
        "/api/configuration/accounts",
        headers=headers,
        json={
            "name": "Conta preservada",
            "kind": "account",
            "opening_balance_cents": 500_000,
            "opening_balance_date": preferences["current_date"],
        },
    )
    assert account_response.status_code == 201
    account_id = account_response.json["id"]
    balance_before = next(
        item["current_balance_cents"]
        for item in client.get("/api/configuration").json["accounts"]
        if item["id"] == account_id
    )

    created = client.post(
        "/api/goals", headers=headers, json=goal_payload()
    )

    assert created.status_code == 201
    goal = created.json
    assert goal["remaining_cents"] == 900_000
    assert goal["progress_basis_points"] == 2_500
    assert goal["months_remaining"] == 11
    assert goal["monthly_contribution_cents"] == 81_819

    second_client = client.application.test_client()
    second_id, second_csrf = register(second_client, "outra-meta@example.com")
    assert second_client.get("/api/goals").json["items"] == []
    foreign_update = second_client.patch(
        f"/api/goals/{goal['id']}",
        headers={"X-CSRF-Token": second_csrf},
        json={"accumulated_amount_cents": 600_000},
    )
    assert foreign_update.status_code == 404

    updated = client.patch(
        f"/api/goals/{goal['id']}",
        headers=headers,
        json={"accumulated_amount_cents": 600_000},
    )
    assert updated.status_code == 200
    assert updated.json["remaining_cents"] == 600_000
    assert updated.json["progress_basis_points"] == 5_000
    assert updated.json["monthly_contribution_cents"] == 54_546
    assert next(
        item["current_balance_cents"]
        for item in client.get("/api/configuration").json["accounts"]
        if item["id"] == account_id
    ) == balance_before
    assert client.get("/api/expenses").json["items"] == []
    assert client.get("/api/incomes").json["items"] == []
    assert client.get("/api/goals").json["items"][0]["id"] == goal["id"]

    target_updated = client.patch(
        f"/api/goals/{goal['id']}",
        headers=headers,
        json={"target_amount_cents": 1_500_000},
    )
    assert target_updated.status_code == 200
    assert target_updated.json["remaining_cents"] == 900_000
    assert target_updated.json["progress_basis_points"] == 4_000
    assert target_updated.json["monthly_contribution_cents"] == 81_819

    unconfirmed = client.delete(
        f"/api/goals/{goal['id']}",
        headers=headers,
        json={"confirmed": False},
    )
    assert unconfirmed.status_code == 400
    deleted = client.delete(
        f"/api/goals/{goal['id']}",
        headers=headers,
        json={"confirmed": True},
    )
    assert deleted.status_code == 200
    assert client.get("/api/goals").json["items"] == []

    with client.application.app_context():
        with db.engine.connect() as connection:
            owner = connection.execute(
                text("SELECT user_id FROM financial_goals WHERE id = :goal_id"),
                {"goal_id": goal["id"]},
            ).scalar_one()
            actions = connection.execute(
                text(
                    """
                    SELECT action FROM audit_events
                    WHERE user_id = :user_id AND entity_type = 'financial_goals'
                      AND entity_id = :goal_id
                    ORDER BY id
                    """
                ),
                {"user_id": owner_id, "goal_id": goal["id"]},
            ).scalars().all()
    assert owner == owner_id
    assert owner != second_id
    assert actions == ["create", "update", "update", "soft_delete"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"target_amount_cents": 0},
        {"target_amount_cents": 12.5},
        {"target_amount_cents": 100_000_000_000},
        {"accumulated_amount_cents": -1},
        {"accumulated_amount_cents": 100_000_000_000},
        {"deadline": "2026-02-30"},
        {"name": " "},
        {"category": ""},
        {"unknown": "campo"},
    ],
)
def test_goal_creation_validates_fields(client, overrides):
    _, csrf_token = register(client, "validacao-meta@example.com")

    response = client.post(
        "/api/goals",
        headers={"X-CSRF-Token": csrf_token},
        json=goal_payload(**overrides),
    )

    assert response.status_code == 400


def test_goals_are_included_in_dashboard(client):
    _, csrf_token = register(client, "dashboard-meta@example.com")
    created = client.post(
        "/api/goals",
        headers={"X-CSRF-Token": csrf_token},
        json=goal_payload(deadline="2099-12-31"),
    )
    assert created.status_code == 201

    dashboard = client.get("/api/dashboard")

    assert dashboard.status_code == 200
    assert dashboard.json["goals"][0]["id"] == created.json["id"]
    assert dashboard.json["goals"][0]["progress_basis_points"] == 2_500


def test_goal_submission_replay_with_same_key_does_not_duplicate(client):
    _, csrf_token = register(client, "idempotencia-meta@example.com")
    headers = {
        "X-CSRF-Token": csrf_token,
        "Idempotency-Key": "create-goal-once",
    }

    first = client.post("/api/goals", headers=headers, json=goal_payload())
    replay = client.post("/api/goals", headers=headers, json=goal_payload())

    assert first.status_code == replay.status_code == 201
    assert first.json == replay.json
    assert replay.headers["Idempotency-Replayed"] == "true"
    assert len(client.get("/api/goals").json["items"]) == 1
