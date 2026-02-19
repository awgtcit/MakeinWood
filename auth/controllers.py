"""
MakeinWood — Auth Controllers (Blueprints)
REST endpoints for authentication.
"""
from flask import Blueprint, request
from auth.services import AuthService
from common.validators import validate_request, RegisterSchema, LoginSchema, RefreshTokenSchema
from common.responses import success_response, error_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
auth_service = AuthService()


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new customer account."""
    data = validate_request(RegisterSchema, request.get_json(silent=True) or {})
    result = auth_service.register(
        email=data["email"],
        password=data["password"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        phone=data.get("phone"),
    )
    return success_response(data=result, message="Account created successfully.", status_code=201)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate and get tokens."""
    data = validate_request(LoginSchema, request.get_json(silent=True) or {})
    result = auth_service.login(email=data["email"], password=data["password"])
    return success_response(data=result, message="Login successful.")


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    """Refresh access token."""
    data = validate_request(RefreshTokenSchema, request.get_json(silent=True) or {})
    result = auth_service.refresh_token(data["refresh_token"])
    return success_response(data=result, message="Token refreshed.")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Logout (client-side token discard; server-side session invalidation for future)."""
    return success_response(message="Logged out successfully.")
