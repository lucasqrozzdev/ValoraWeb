from flask import Blueprint, g, jsonify, request

from app.investments.service import InvestmentService
from app.repositories import RepositoryValidationError


investments_bp = Blueprint("investments", __name__, url_prefix="/api/investments")
service = InvestmentService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@investments_bp.get("")
def list_investments():
    return jsonify(service.list_investments(g.auth_user["id"]))


@investments_bp.post("")
def create_investment():
    return jsonify(
        service.create_investment(g.auth_user["id"], _payload())
    ), 201


@investments_bp.post("/<int:investment_id>/movements")
def create_movement(investment_id):
    return jsonify(
        service.create_movement(g.auth_user["id"], investment_id, _payload())
    ), 201


@investments_bp.patch("/<int:investment_id>/movements/<int:movement_id>")
def update_movement(investment_id, movement_id):
    return jsonify(
        service.update_movement(
            g.auth_user["id"], investment_id, movement_id, _payload()
        )
    )


@investments_bp.delete("/<int:investment_id>/movements/<int:movement_id>")
def delete_movement(investment_id, movement_id):
    payload = _payload()
    if payload.get("confirmed") is not True:
        raise RepositoryValidationError(
            "Confirme explicitamente a exclusão da movimentação."
        )
    service.delete_movement(g.auth_user["id"], investment_id, movement_id)
    return jsonify({"deleted": True})
