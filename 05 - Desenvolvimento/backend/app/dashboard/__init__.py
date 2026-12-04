from flask import Blueprint, g, jsonify, request

from app.dashboard.service import DashboardService


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")
dashboard_service = DashboardService()


@dashboard_bp.get("")
def get_dashboard():
    return jsonify(dashboard_service.get_dashboard(g.auth_user["id"], request.args))
