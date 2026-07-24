"""
MakeinWood — OAuth (Sign in with Google / Apple)

Redirect-based OpenID Connect flow. We verify the provider's id_token
signature locally against their JWKS, then find-or-create a user by the
provider's *verified* email and issue our own JWT pair (same as password login).

Accounts are linked by verified email only. Google (email_verified claim) and
Apple (emails are always verified) both attest this, so email matching is safe.
# ponytail: link by verified email, no oauth_accounts table — add one only if
# you need provider-specific unlinking or unverified-email providers.
"""
import time
import uuid

import jwt
import requests
import structlog
from flask import current_app

from common.exceptions import AuthenticationError, ExternalServiceError, ValidationError

logger = structlog.get_logger(__name__)

_HTTP_TIMEOUT = 10  # seconds

PROVIDERS = {
    "google": {
        "authorize": "https://accounts.google.com/o/oauth2/v2/auth",
        "token": "https://oauth2.googleapis.com/token",
        "jwks": "https://www.googleapis.com/oauth2/v3/certs",
        # Google issues either form; accept both.
        "issuers": ("https://accounts.google.com", "accounts.google.com"),
        "scope": "openid email profile",
        "response_mode": None,  # default query
    },
    "apple": {
        "authorize": "https://appleid.apple.com/auth/authorize",
        "token": "https://appleid.apple.com/auth/token",
        "jwks": "https://appleid.apple.com/auth/keys",
        "issuers": ("https://appleid.apple.com",),
        "scope": "name email",
        "response_mode": "form_post",  # required when requesting name/email
    },
}

# PyJWKClient caches keys internally; one client per provider process-wide.
_jwks_clients = {}


def _jwks_client(provider: str):
    if provider not in _jwks_clients:
        _jwks_clients[provider] = jwt.PyJWKClient(PROVIDERS[provider]["jwks"])
    return _jwks_clients[provider]


def _redirect_uri(provider: str) -> str:
    base = current_app.config["APP_URL"].rstrip("/")
    return f"{base}/api/v1/auth/oauth/{provider}/callback"


def _client_id(provider: str) -> str:
    return current_app.config.get(
        "GOOGLE_CLIENT_ID" if provider == "google" else "APPLE_CLIENT_ID", ""
    )


def is_configured(provider: str) -> bool:
    if provider == "google":
        return bool(current_app.config.get("GOOGLE_CLIENT_ID")
                    and current_app.config.get("GOOGLE_CLIENT_SECRET"))
    if provider == "apple":
        c = current_app.config
        return bool(c.get("APPLE_CLIENT_ID") and c.get("APPLE_TEAM_ID")
                    and c.get("APPLE_KEY_ID") and c.get("APPLE_PRIVATE_KEY"))
    return False


def build_authorize_url(provider: str, state: str, nonce: str) -> str:
    from urllib.parse import urlencode

    p = PROVIDERS[provider]
    params = {
        "client_id": _client_id(provider),
        "redirect_uri": _redirect_uri(provider),
        "response_type": "code",
        "scope": p["scope"],
        "state": state,
        "nonce": nonce,
    }
    if p["response_mode"]:
        params["response_mode"] = p["response_mode"]
    return f"{p['authorize']}?{urlencode(params)}"


def _apple_client_secret() -> str:
    """Generate Apple's ES256 client-secret JWT from the .p8 private key.
    # ponytail: regenerate per call (cheap); cache if Apple sign-in volume grows."""
    c = current_app.config
    private_key = c["APPLE_PRIVATE_KEY"].replace("\\n", "\n")
    now = int(time.time())
    return jwt.encode(
        {
            "iss": c["APPLE_TEAM_ID"],
            "iat": now,
            "exp": now + 3600,
            "aud": "https://appleid.apple.com",
            "sub": c["APPLE_CLIENT_ID"],
        },
        private_key,
        algorithm="ES256",
        headers={"kid": c["APPLE_KEY_ID"]},
    )


def _client_secret(provider: str) -> str:
    if provider == "google":
        return current_app.config["GOOGLE_CLIENT_SECRET"]
    return _apple_client_secret()


def exchange_and_verify(provider: str, code: str, expected_nonce: str) -> dict:
    """Exchange auth code for tokens, verify the id_token, return claims dict
    with normalized keys: email, first_name, last_name."""
    p = PROVIDERS[provider]

    try:
        resp = requests.post(
            p["token"],
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": _redirect_uri(provider),
                "client_id": _client_id(provider),
                "client_secret": _client_secret(provider),
            },
            headers={"Accept": "application/json"},
            timeout=_HTTP_TIMEOUT,
        )
    except requests.RequestException as e:
        raise ExternalServiceError(provider, "Could not reach the sign-in provider.") from e

    if resp.status_code != 200:
        logger.warning("oauth_token_exchange_failed", provider=provider, status=resp.status_code)
        raise AuthenticationError("Sign-in failed. Please try again.")

    id_token = resp.json().get("id_token")
    if not id_token:
        raise AuthenticationError("Sign-in provider did not return an identity token.")

    try:
        signing_key = _jwks_client(provider).get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=_client_id(provider),
            # Issuer verified manually below (Google uses two forms).
            options={"verify_iss": False},
        )
    except jwt.PyJWTError as e:
        logger.warning("oauth_id_token_invalid", provider=provider, error=str(e))
        raise AuthenticationError("Could not verify your identity with the provider.") from e

    if claims.get("iss") not in p["issuers"]:
        raise AuthenticationError("Identity token from an unexpected issuer.")

    if expected_nonce and claims.get("nonce") != expected_nonce:
        raise AuthenticationError("Sign-in verification failed (nonce mismatch).")

    email = claims.get("email")
    if not email:
        raise AuthenticationError("Your provider account did not share an email address.")

    # Google exposes email_verified; Apple emails are always verified.
    if provider == "google" and not claims.get("email_verified"):
        raise AuthenticationError("Your Google email is not verified.")

    return {
        "email": email.lower().strip(),
        "first_name": (claims.get("given_name") or "").strip(),
        "last_name": (claims.get("family_name") or "").strip(),
    }
