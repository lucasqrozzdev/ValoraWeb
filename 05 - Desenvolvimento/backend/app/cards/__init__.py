from flask import Blueprint, g, jsonify, request

from app.cards.service import CardService
from app.repositories import RepositoryValidationError


cards_bp = Blueprint("cards", __name__, url_prefix="/api/cards")
service = CardService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@cards_bp.get("")
def list_cards():
    return jsonify(service.list_cards(g.auth_user["id"]))


@cards_bp.post("")
def create_card():
    return jsonify(service.create_card(g.auth_user["id"], _payload())), 201


@cards_bp.patch("/<int:card_id>")
def update_card(card_id):
    return jsonify(
        service.update_parameters(g.auth_user["id"], card_id, _payload())
    )


@cards_bp.get("/<int:card_id>/history")
def get_card_history(card_id):
    return jsonify(service.get_history(g.auth_user["id"], card_id))


@cards_bp.get("/<int:card_id>/panel")
def get_card_panel(card_id):
    return jsonify(
        service.get_panel(
            g.auth_user["id"], card_id, request.args.get("competence")
        )
    )


@cards_bp.get("/<int:card_id>/purchases")
def list_card_purchases(card_id):
    return jsonify(service.list_purchases(g.auth_user["id"], card_id))


@cards_bp.get("/<int:card_id>/invoices")
def list_card_invoices(card_id):
    return jsonify(service.list_invoices(g.auth_user["id"], card_id))


@cards_bp.get("/<int:card_id>/invoices/<int:invoice_id>")
def get_card_invoice(card_id, invoice_id):
    return jsonify(service.get_invoice(g.auth_user["id"], card_id, invoice_id))


@cards_bp.post("/<int:card_id>/invoices/<int:invoice_id>/pay")
def pay_card_invoice(card_id, invoice_id):
    return jsonify(
        service.pay_invoice(
            g.auth_user["id"], card_id, invoice_id, _payload()
        )
    )


@cards_bp.post("/<int:card_id>/purchases")
def create_card_purchase(card_id):
    return jsonify(
        service.create_purchase(g.auth_user["id"], card_id, _payload())
    ), 201


@cards_bp.patch("/<int:card_id>/purchases/<int:purchase_id>")
def update_card_purchase(card_id, purchase_id):
    return jsonify(
        service.update_purchase(
            g.auth_user["id"], card_id, purchase_id, _payload()
        )
    )


@cards_bp.post("/<int:card_id>/purchases/<int:purchase_id>/cancel")
def cancel_card_purchase(card_id, purchase_id):
    if _payload().get("confirmed") is not True:
        raise RepositoryValidationError("Confirme o cancelamento da compra.")
    return jsonify(
        service.cancel_purchase(g.auth_user["id"], card_id, purchase_id)
    )


@cards_bp.post("/<int:card_id>/activate")
def activate_card(card_id):
    return jsonify(service.set_active(g.auth_user["id"], card_id, True))


@cards_bp.post("/<int:card_id>/deactivate")
def deactivate_card(card_id):
    return jsonify(service.set_active(g.auth_user["id"], card_id, False))
