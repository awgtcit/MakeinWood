"""
MakeinWood — Security Utilities
Encryption, hashing, PII masking, and token generation.
"""
import hashlib
import hmac
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from flask import current_app


def hash_password(password: str) -> str:
    """Hash a password using bcrypt with cost factor 12."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def generate_jwt(user_id: str, roles: list, token_type: str = "access", **kwargs) -> str:
    """Generate a signed JWT token."""
    secret = current_app.config["JWT_SECRET_KEY"]
    if token_type == "access":
        expires = current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
    else:
        expires = current_app.config["JWT_REFRESH_TOKEN_EXPIRES"]

    extra = kwargs if kwargs else {}
    payload = {
        "sub": str(user_id),
        "roles": roles,
        "type": token_type,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + expires,
        "jti": str(uuid.uuid4()),
        **extra,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_jwt(token: str) -> dict:
    """Decode and validate a JWT token."""
    secret = current_app.config["JWT_SECRET_KEY"]
    return jwt.decode(token, secret, algorithms=["HS256"])


def generate_token(length: int = 64) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_short_token(length: int = 6) -> str:
    """Generate a short numeric token (for MFA, verification codes)."""
    return "".join([str(secrets.randbelow(10)) for _ in range(length)])


def hash_token(token: str) -> str:
    """Hash a token for storage (e.g., refresh tokens, API keys)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_hmac_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify an HMAC-SHA256 signature (for webhooks)."""
    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def mask_email(email: str) -> str:
    """Mask an email address: john@example.com → j***@***.com"""
    if not email or "@" not in email:
        return "***"
    local, domain = email.rsplit("@", 1)
    return f"{local[0]}***@***{domain[-4:]}" if len(local) > 0 else f"***@***{domain[-4:]}"


def mask_phone(phone: str) -> str:
    """Mask a phone number: +919876543210 → ***3210"""
    if not phone or len(phone) < 4:
        return "***"
    return f"***{phone[-4:]}"


def generate_order_number() -> str:
    """Generate a unique order number: MIW-YYYYMMDD-XXXX"""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_part = secrets.randbelow(10000)
    return f"MIW-{date_part}-{random_part:04d}"
