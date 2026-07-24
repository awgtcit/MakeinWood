"""
MakeinWood — Auth Controllers (Blueprints)
REST endpoints for authentication.
"""
import json
from urllib.parse import urlencode

from flask import Blueprint, request, session, redirect, render_template
from auth.services import AuthService
from auth import oauth
from common.security import generate_token
from common.validators import validate_request, RegisterSchema, LoginSchema, RefreshTokenSchema
from common.responses import success_response, error_response
from common.exceptions import MakeInWoodError

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
auth_service = AuthService()


def _login_error_redirect(message: str):
    return redirect("/login?" + urlencode({"oauth_error": message}))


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


@auth_bp.route("/oauth/<provider>/start", methods=["GET"])
def oauth_start(provider):
    """Kick off Sign in with Google / Apple: set CSRF state + nonce, redirect."""
    if provider not in oauth.PROVIDERS:
        return _login_error_redirect("Unknown sign-in provider.")
    if not oauth.is_configured(provider):
        return _login_error_redirect(
            f"{provider.capitalize()} sign-in isn't configured yet — please use email and password."
        )

    state = generate_token(24)
    nonce = generate_token(24)
    # Keep pending flows keyed by state so a second click / extra tab doesn't
    # clobber the first (single-slot storage was the cause of spurious
    # "verification failed" errors). Cap to bound the signed-cookie size.
    pending = session.get("oauth_pending", {})
    if len(pending) >= 5:
        pending = {}
    pending[state] = {"provider": provider, "nonce": nonce}
    session["oauth_pending"] = pending
    return redirect(oauth.build_authorize_url(provider, state, nonce))


@auth_bp.route("/oauth/<provider>/callback", methods=["GET", "POST"])
def oauth_callback(provider):
    """Handle the provider redirect: verify state, exchange code, issue tokens."""
    if provider not in oauth.PROVIDERS:
        return _login_error_redirect("Unknown sign-in provider.")

    # Apple posts (form_post); Google uses query params.
    src = request.form if request.method == "POST" else request.args

    if src.get("error"):
        return _login_error_redirect("Sign-in was cancelled.")

    state = src.get("state")
    pending = session.get("oauth_pending", {})
    entry = pending.pop(state, None) if state else None
    session["oauth_pending"] = pending  # persist the removal
    if not entry or entry.get("provider") != provider:
        return _login_error_redirect("Sign-in verification failed. Please try again.")
    expected_nonce = entry["nonce"]

    code = src.get("code")
    if not code:
        return _login_error_redirect("Sign-in provider did not return an authorization code.")

    try:
        claims = oauth.exchange_and_verify(provider, code, expected_nonce)

        # Apple sends the user's name only on first authorization, in a separate
        # `user` JSON field on the POST body — prefer it when present.
        first_name, last_name = claims["first_name"], claims["last_name"]
        if provider == "apple" and src.get("user"):
            try:
                name = (json.loads(src.get("user")) or {}).get("name", {})
                first_name = name.get("firstName") or first_name
                last_name = name.get("lastName") or last_name
            except (ValueError, TypeError):
                pass

        result = auth_service.login_or_create_oauth(
            email=claims["email"], first_name=first_name, last_name=last_name
        )
    except MakeInWoodError as e:
        return _login_error_redirect(e.message)

    return render_template("auth/oauth_callback.html", auth=result)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Logout (client-side token discard; server-side session invalidation for future)."""
    return success_response(message="Logged out successfully.")
