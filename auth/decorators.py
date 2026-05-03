"""
MakeinWood — Authentication Decorators & Middleware
JWT validation, permission checking.
"""
import functools
import structlog
from flask import request, g
from common.security import decode_jwt
from common.exceptions import AuthenticationError, AuthorizationError

logger = structlog.get_logger(__name__)


def authenticate():
    """
    Before-request handler: validate JWT and populate g.current_user.
    Called automatically by the middleware for protected routes.
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise AuthenticationError("Missing or invalid Authorization header.")

    token = auth_header[7:]
    try:
        payload = decode_jwt(token)
    except Exception as e:
        logger.warning("jwt_validation_failed", error=str(e))
        raise AuthenticationError("Invalid or expired token.")

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type.")

    g.current_user_id = payload["sub"]
    g.current_user_roles = payload.get("roles", [])
    g.jwt_payload = payload


def require_auth(f):
    """Decorator: require a valid JWT token."""

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        authenticate()
        return f(*args, **kwargs)

    return decorated


def require_permissions(*permissions):
    """
    Decorator: require specific permissions.
    Usage: @require_permissions('products.create', 'products.edit')
    
    Checks if the user's roles have ALL specified permissions.
    """

    def decorator(f):
        @functools.wraps(f)
        def decorated(*args, **kwargs):
            # First authenticate
            authenticate()

            # Check permissions
            user_roles = g.current_user_roles or []

            # Super admin bypasses all permission checks
            if "super_admin" in user_roles:
                return f(*args, **kwargs)

            # Load permissions for user's roles from cache/DB
            # For now, use a simple in-memory check
            # In production, this would query the role_permissions table
            user_perms = _get_user_permissions(g.current_user_id, user_roles)

            for perm in permissions:
                if perm not in user_perms:
                    logger.warning(
                        "permission_denied",
                        user_id=g.current_user_id,
                        required=perm,
                        user_perms=list(user_perms),
                    )
                    raise AuthorizationError(
                        f"Missing required permission: {perm}"
                    )

            return f(*args, **kwargs)

        return decorated

    return decorator


def optional_auth(f):
    """Decorator: attempt auth but don't require it (for public routes with optional user context)."""

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                authenticate()
            except AuthenticationError:
                pass  # Continue without auth
        return f(*args, **kwargs)

    return decorated


# ── Permission Cache (TTL-based, in-memory) ──
_permission_cache = {}  # key: frozenset(roles) → (permissions_set, timestamp)
_PERMISSION_CACHE_TTL = 300  # 5 minutes


def _get_user_permissions(user_id: str, roles: list) -> set:
    """
    Fetch permissions for a user's roles.
    Uses a 5-minute in-memory cache keyed by role set to avoid
    a DB round-trip on every protected request.
    """
    import time
    from common.database import ConnectionPool

    cache_key = frozenset(roles)
    now = time.time()

    # Check cache
    if cache_key in _permission_cache:
        cached_perms, cached_at = _permission_cache[cache_key]
        if now - cached_at < _PERMISSION_CACHE_TTL:
            return cached_perms

    try:
        pool = ConnectionPool.get_instance()
        conn = pool.get()
        try:
            cursor = conn.cursor()
            # Build placeholders for role names
            placeholders = ",".join(["?" for _ in roles])
            cursor.execute(
                f"""
                SELECT DISTINCT p.code AS permission
                FROM permissions p
                JOIN role_permissions rp ON p.id = rp.permission_id
                JOIN roles r ON r.id = rp.role_id
                WHERE r.name IN ({placeholders})
                """,
                roles,
            )
            perms = {row[0] for row in cursor.fetchall()}
            cursor.close()

            # Store in cache
            _permission_cache[cache_key] = (perms, now)

            return perms
        finally:
            pool.release(conn)
    except Exception as e:
        logger.error("permission_lookup_failed", error=str(e))
        return set()
