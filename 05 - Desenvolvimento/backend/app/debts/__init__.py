from flask import Blueprint, g, jsonify, request

from app.debts.service import DebtService
from app.repositories import RepositoryValidationError


debts_bp = Blueprint("debts", __name__, url_prefix="/api/debts")
service = DebtService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@debts_bp.get("")
def list_debts():
    return jsonify(service.list_debts(g.auth_user["id"]))


@debts_bp.post("")
def create_debt():
    return jsonify(service.create_debt(g.auth_user["id"], _payload())), 201


@debts_bp.post("/<int:debt_id>/installments/<int:installment_id>/pay")
def pay_installment(debt_id, installment_id):
    return jsonify(
        service.pay_installment(
            g.auth_user["id"], debt_id, installment_id, _payload()
        )
    )
