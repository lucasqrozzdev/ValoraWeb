from flask import Blueprint, g, jsonify, request

from app.incomes.service import IncomeService
from app.repositories import RepositoryValidationError


incomes_bp = Blueprint("incomes", __name__, url_prefix="/api/incomes")
service = IncomeService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@incomes_bp.get("")
def list_incomes():
    return jsonify(service.list_incomes(g.auth_user["id"], request.args))


@incomes_bp.post("")
def create_income():
    return jsonify(service.create_income(g.auth_user["id"], _payload())), 201


@incomes_bp.patch("/<int:income_id>")
def update_income(income_id):
    return jsonify(
        service.update_income(g.auth_user["id"], income_id, _payload())
    )


@incomes_bp.delete("/<int:income_id>")
def delete_income(income_id):
    payload = _payload()
    if payload.get("confirmed") is not True:
        raise RepositoryValidationError(
            "Confirme explicitamente a exclusão da receita."
        )
    service.delete_income(g.auth_user["id"], income_id)
    return jsonify({"deleted": True})


@incomes_bp.post("/<int:income_id>/receive")
def receive_income(income_id):
    return jsonify(
        service.receive_income(g.auth_user["id"], income_id, _payload())
    )


@incomes_bp.post("/recurrences/generate")
def generate_recurrences():
    payload = _payload()
    return jsonify(
        service.generate_recurrences(
            g.auth_user["id"], payload.get("through_date")
        )
    )
