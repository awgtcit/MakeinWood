"""
MakeinWood — Auth Service Layer
Business logic for authentication, registration, token management.
"""
import uuid
import structlog
from datetime import datetime, timezone

from common.database import pyodbc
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

    def _get_users_table_columns(self) -> set:
        """Return available column names in users table (lowercased)."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_NAME = 'users'
                """
            )
            return {str(row[0]).lower() for row in cursor.fetchall()}

    def _insert_user_compat(
        self,
        cursor,
        user_id: str,
        email: str,
        pw_hash: str,
        first_name: str,
        last_name: str,
        phone: str = None,
    ) -> None:
        """Insert user row while supporting legacy and modern schemas."""
        available_cols = self._get_users_table_columns()

        # Required columns for auth logic.
        data = {
            "id": user_id,
            "email": email,
            "password_hash": pw_hash,
            "first_name": first_name,
            "last_name": last_name,
        }

        if "phone" in available_cols:
            data["phone"] = phone
        if "status" in available_cols:
            data["status"] = "active"
        if "is_active" in available_cols:
            data["is_active"] = True

        raw_now_columns = {"created_at", "updated_at"}
        insert_columns = []
        placeholders = []
        params = []

        for col in [
            "id",
            "email",
            "password_hash",
            "first_name",
            "last_name",
            "phone",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]:
            if col not in available_cols:
                continue

            insert_columns.append(col)
            if col in raw_now_columns:
                placeholders.append("GETUTCDATE()")
            else:
                placeholders.append("?")
                params.append(data.get(col))

        query = f"INSERT INTO users ({', '.join(insert_columns)}) VALUES ({', '.join(placeholders)})"
        cursor.execute(query, tuple(params))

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

            # Create user in a schema-compatible way.
            self._insert_user_compat(cursor, user_id, email, pw_hash, first_name, last_name, phone)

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
                SELECT u.id, u.email, u.password_hash, u.first_name, u.last_name
                FROM users u
                WHERE u.email = ?
                """,
                (email,),
            )
            row = cursor.fetchone()

        if not row:
            raise AuthenticationError("Invalid email or password.")

        user_id, email, pw_hash, first_name, last_name = row

        # Backward-compatibility for older schemas where optional account columns
        # (status, mfa_enabled) may not exist yet.
        status = "active"
        mfa_enabled = False

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()

            try:
                cursor.execute("SELECT status FROM users WHERE id = ?", (user_id,))
                status_row = cursor.fetchone()
                if status_row and status_row[0]:
                    status = status_row[0]
            except pyodbc.ProgrammingError:
                try:
                    cursor.execute("SELECT is_active FROM users WHERE id = ?", (user_id,))
                    active_row = cursor.fetchone()
                    if active_row and active_row[0] is not None and not bool(active_row[0]):
                        status = "inactive"
                except pyodbc.ProgrammingError:
                    # Legacy schema has neither status nor is_active; treat as active.
                    pass

            try:
                cursor.execute("SELECT mfa_enabled FROM users WHERE id = ?", (user_id,))
                mfa_row = cursor.fetchone()
                if mfa_row and mfa_row[0] is not None:
                    mfa_enabled = bool(mfa_row[0])
            except pyodbc.ProgrammingError:
                # Legacy schema without MFA support.
                pass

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

    def login_or_create_oauth(self, email: str, first_name: str = "", last_name: str = "") -> dict:
        """Log in (or create on first use) a user authenticated via an OAuth
        provider. The caller MUST have already verified the email with the
        provider. Returns the same shape as login()."""
        email = email.lower().strip()

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, first_name, last_name FROM users WHERE email = ?", (email,)
            )
            row = cursor.fetchone()

        if row:
            user_id, first_name, last_name = row
            with TransactionManager() as txn:
                cursor = txn.cursor()
                cursor.execute(
                    "UPDATE users SET last_login_at = GETUTCDATE() WHERE id = ?", (user_id,)
                )
                txn.commit()
        else:
            user_id = str(uuid.uuid4())
            # OAuth users have no password; store an unusable random hash so the
            # NOT NULL constraint holds and password login is impossible for them.
            pw_hash = hash_password(generate_token(32))
            with TransactionManager() as txn:
                cursor = txn.cursor()
                self._insert_user_compat(
                    cursor, user_id, email, pw_hash,
                    first_name or email.split("@")[0], last_name or "",
                )
                cursor.execute("SELECT id FROM roles WHERE name = 'customer'")
                role_row = cursor.fetchone()
                if role_row:
                    cursor.execute(
                        "INSERT INTO user_roles (user_id, role_id, assigned_at) "
                        "VALUES (?, ?, GETUTCDATE())",
                        (user_id, role_row[0]),
                    )
                txn.commit()
            audit_log("user.registered", resource_type="user", resource_id=user_id,
                      details={"email": email, "via": "oauth"}, actor_id=user_id)

        roles = self._get_user_roles(user_id)
        tokens = self._generate_token_pair(user_id, roles, name=first_name)

        audit_log("auth.login_success", resource_type="user", resource_id=user_id,
                  details={"via": "oauth"}, actor_id=user_id)
        logger.info("user_logged_in_oauth", user_id=user_id)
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
