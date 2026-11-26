from flask import Blueprint, g, jsonify, request

from app.expenses.service import ExpenseService
from app.repositories import RepositoryValidationError


expenses_bp = Blueprint("expenses", __name__, url_prefix="/api/expenses")
service = ExpenseService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@expenses_bp.get("")
def list_expenses():
    return jsonify(service.list_expenses(g.auth_user["id"], request.args))


@expenses_bp.post("")
def create_expense():
    return jsonify(service.create_expense(g.auth_user["id"], _payload())), 201


@expenses_bp.patch("/<int:expense_id>")
def update_expense(expense_id):
    return jsonify(
        service.update_expense(g.auth_user["id"], expense_id, _payload())
    )


@expenses_bp.delete("/<int:expense_id>")
def delete_expense(expense_id):
    payload = _payload()
    if payload.get("confirmed") is not True:
        raise RepositoryValidationError(
            "Confirme explicitamente a exclusão da despesa."
        )
    service.delete_expense(g.auth_user["id"], expense_id)
    return jsonify({"deleted": True})


@expenses_bp.post("/<int:expense_id>/pay")
def pay_expense(expense_id):
    return jsonify(
        service.pay_expense(g.auth_user["id"], expense_id, _payload())
    )


@expenses_bp.post("/recurrences/generate")
def generate_recurrences():
    payload = _payload()
    return jsonify(
        service.generate_recurrences(
            g.auth_user["id"], payload.get("through_date")
        )
    )
