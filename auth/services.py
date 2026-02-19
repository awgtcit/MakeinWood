"""
MakeinWood — Auth Service Layer
Business logic for authentication, registration, token management.
"""
import uuid
import structlog
from datetime import datetime, timezone

from common.security import (
    hash_password,
    verify_password,
    generate_jwt,
    generate_token,
    hash_token,
)
from common.transaction import TransactionManager, ReadOnlyConnection
from common.audit import audit_log
from common.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

logger = structlog.get_logger(__name__)


class AuthService:
    """Authentication business logic."""

    def register(self, email: str, password: str, first_name: str, last_name: str, phone: str = None) -> dict:
        """Register a new customer account."""
        # Check if email already exists
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
            if cursor.fetchone():
                raise ConflictError("An account with this email already exists.")

        user_id = str(uuid.uuid4())
        pw_hash = hash_password(password)

        with TransactionManager() as txn:
            cursor = txn.cursor()

            # Create user
            cursor.execute(
                """
                INSERT INTO users (id, email, password_hash, first_name, last_name, phone, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'active', GETUTCDATE(), GETUTCDATE())
                """,
                (user_id, email, pw_hash, first_name, last_name, phone),
            )

            # Assign default customer role
            cursor.execute("SELECT id FROM roles WHERE name = 'customer'")
            role_row = cursor.fetchone()
            if role_row:
                cursor.execute(
                    "INSERT INTO user_roles (user_id, role_id, assigned_at) VALUES (?, ?, GETUTCDATE())",
                    (user_id, role_row[0]),
                )

            txn.commit()

        audit_log("user.registered", resource_type="user", resource_id=user_id,
                  details={"email": email}, actor_id=user_id)

        # Generate tokens
        tokens = self._generate_token_pair(user_id, ["customer"], name=first_name)

        logger.info("user_registered", user_id=user_id, email=email)
        return {
            "user": {
                "id": user_id,
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
            },
            **tokens,
        }

    def login(self, email: str, password: str) -> dict:
        """Authenticate a user and return tokens."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT u.id, u.email, u.password_hash, u.first_name, u.last_name, 
                       u.status, u.mfa_enabled
                FROM users u 
                WHERE u.email = ?
                """,
                (email,),
            )
            row = cursor.fetchone()

        if not row:
            raise AuthenticationError("Invalid email or password.")

        user_id, email, pw_hash, first_name, last_name, status, mfa_enabled = row

        if status != "active":
            raise AuthenticationError("Account is suspended or deleted.")

        if not verify_password(password, pw_hash):
            audit_log("auth.login_failed", resource_type="user", resource_id=user_id,
                      details={"reason": "invalid_password"}, actor_id=user_id)
            raise AuthenticationError("Invalid email or password.")

        # Get user roles
        roles = self._get_user_roles(user_id)

        # Update last login
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                "UPDATE users SET last_login_at = GETUTCDATE() WHERE id = ?",
                (user_id,),
            )
            txn.commit()

        tokens = self._generate_token_pair(user_id, roles, name=first_name)

        audit_log("auth.login_success", resource_type="user", resource_id=user_id,
                  actor_id=user_id)

        logger.info("user_logged_in", user_id=user_id)
        return {
            "user": {
                "id": user_id,
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "roles": roles,
            },
            **tokens,
        }

    def refresh_token(self, refresh_token: str) -> dict:
        """Refresh an access token using a valid refresh token."""
        from common.security import decode_jwt

        try:
            payload = decode_jwt(refresh_token)
        except Exception:
            raise AuthenticationError("Invalid or expired refresh token.")

        if payload.get("type") != "refresh":
            raise AuthenticationError("Invalid token type.")

        user_id = payload["sub"]
        roles = self._get_user_roles(user_id)
        tokens = self._generate_token_pair(user_id, roles)

        logger.info("token_refreshed", user_id=user_id)
        return tokens

    def _generate_token_pair(self, user_id: str, roles: list, name: str = None) -> dict:
        """Generate access + refresh token pair."""
        extra = {"name": name} if name else {}
        access_token = generate_jwt(user_id, roles, "access", **extra)
        refresh_token = generate_jwt(user_id, roles, "refresh")
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
        }

    def _get_user_roles(self, user_id: str) -> list:
        """Get role names for a user."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT r.name
                FROM roles r
                JOIN user_roles ur ON r.id = ur.role_id
                WHERE ur.user_id = ?
                """,
                (user_id,),
            )
            return [row[0] for row in cursor.fetchall()]
