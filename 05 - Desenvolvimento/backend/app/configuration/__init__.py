from flask import Blueprint, g, jsonify, request

from app.configuration.service import ConfigurationService
from app.repositories import RepositoryValidationError


configuration_bp = Blueprint(
    "configuration", __name__, url_prefix="/api/configuration"
)
service = ConfigurationService()


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise RepositoryValidationError("Envie um objeto JSON válido.")
    return payload


@configuration_bp.get("")
def get_configuration():
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    return jsonify(service.get_configuration(g.auth_user["id"], include_inactive))


@configuration_bp.post("/<entity>")
def create_item(entity):
    item = service.create_item(entity, g.auth_user["id"], _payload())
    return jsonify(item), 201


@configuration_bp.patch("/<entity>/<int:record_id>")
def update_item(entity, record_id):
    return jsonify(
        service.update_item(entity, g.auth_user["id"], record_id, _payload())
    )


@configuration_bp.delete("/<entity>/<int:record_id>")
def delete_item(entity, record_id):
    result = service.delete_item(entity, g.auth_user["id"], record_id)
    if result["linked"]:
        return jsonify(
            {
                "error": result["message"],
                "can_deactivate": True,
            }
        ), 409
    return jsonify({"deleted": True})


@configuration_bp.post("/<entity>/<int:record_id>/deactivate")
def deactivate_item(entity, record_id):
    return jsonify(
        service.set_active(entity, g.auth_user["id"], record_id, False)
    )


@configuration_bp.post("/<entity>/<int:record_id>/activate")
def activate_item(entity, record_id):
    return jsonify(
        service.set_active(entity, g.auth_user["id"], record_id, True)
    )


@configuration_bp.get("/transfers")
def list_transfers():
    return jsonify(service.list_transfers(g.auth_user["id"]))


@configuration_bp.post("/transfers")
def create_transfer():
    item = service.create_transfer(g.auth_user["id"], _payload())
    return jsonify(item), 201


@configuration_bp.get("/preferences")
def get_preferences():
    return jsonify(service.get_preferences(g.auth_user["id"]))


@configuration_bp.patch("/preferences")
def update_preferences():
    return jsonify(
        service.update_preferences(g.auth_user["id"], _payload())
    )
