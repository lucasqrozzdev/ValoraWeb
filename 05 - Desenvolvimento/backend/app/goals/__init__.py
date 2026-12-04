from flask import Blueprint, g, jsonify, request

from app.goals.service import GoalService
from app.repositories import RepositoryValidationError


goals_bp = Blueprint("goals", __name__, url_prefix="/api/goals")
service = GoalService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@goals_bp.get("")
def list_goals():
    return jsonify(service.list_goals(g.auth_user["id"]))


@goals_bp.post("")
def create_goal():
    return jsonify(service.create_goal(g.auth_user["id"], _payload())), 201


@goals_bp.patch("/<int:goal_id>")
def update_goal(goal_id):
    return jsonify(
        service.update_goal(g.auth_user["id"], goal_id, _payload())
    )


@goals_bp.delete("/<int:goal_id>")
def delete_goal(goal_id):
    if _payload().get("confirmed") is not True:
        raise RepositoryValidationError(
            "Confirme explicitamente a exclusão da meta."
        )
    service.delete_goal(g.auth_user["id"], goal_id)
    return jsonify({"deleted": True})
