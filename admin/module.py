"""
MakeinWood — Admin Settings Module
Store settings, RBAC management, feature flags, staff management, and audit log viewer.
"""
import uuid
import json
import structlog
from flask import Blueprint, request, g
from common.transaction import TransactionManager, ReadOnlyConnection
from common.responses import success_response, paginated_response
from common.pagination import paginate_query
from common.exceptions import NotFoundError, ValidationError
from common.audit import audit_log
from auth.decorators import require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Store Settings
# ──────────────────────────────────────────────

settings_bp = Blueprint("admin_settings", __name__, url_prefix="/api/v1/admin/settings")


@settings_bp.route("", methods=["GET"])
@require_permissions("settings.read")
def get_settings():
    """Get all store settings."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT setting_key, setting_value, category, description FROM store_settings ORDER BY category, setting_key")
        columns = [desc[0] for desc in cursor.description]
        settings = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    # Group by category
    grouped = {}
    for s in settings:
        cat = s.pop("category", "general")
        grouped.setdefault(cat, []).append(s)
    return success_response(data=grouped)


@settings_bp.route("", methods=["PATCH"])
@require_permissions("settings.write")
def update_settings():
    """Bulk update store settings."""
    data = request.get_json(silent=True) or {}
    with TransactionManager() as txn:
        cursor = txn.cursor()
        for key, value in data.items():
            cursor.execute(
                """
                MERGE store_settings AS target
                USING (SELECT ? AS setting_key, ? AS setting_value) AS source
                ON target.setting_key = source.setting_key
                WHEN MATCHED THEN UPDATE SET setting_value = source.setting_value, updated_at = GETUTCDATE()
                WHEN NOT MATCHED THEN INSERT (setting_key, setting_value, created_at, updated_at) 
                     VALUES (source.setting_key, source.setting_value, GETUTCDATE(), GETUTCDATE());
                """,
                (key, str(value)),
            )
        txn.commit()

    audit_log("settings.updated", resource_type="store_settings",
              details={"keys": list(data.keys())}, actor_id=g.current_user_id)
    return success_response(message="Settings updated.")


# ──────────────────────────────────────────────
# Feature Flags
# ──────────────────────────────────────────────

flags_bp = Blueprint("feature_flags", __name__, url_prefix="/api/v1/admin/feature-flags")


@flags_bp.route("", methods=["GET"])
@require_permissions("settings.read")
def list_flags():
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM feature_flags ORDER BY flag_key")
        columns = [desc[0] for desc in cursor.description]
        flags = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return success_response(data=flags)


@flags_bp.route("/<flag_key>", methods=["PATCH"])
@require_permissions("settings.write")
def toggle_flag(flag_key):
    data = request.get_json(silent=True) or {}
    is_enabled = data.get("is_enabled")
    if is_enabled is None:
        raise ValidationError("is_enabled is required.")

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            "UPDATE feature_flags SET is_enabled = ?, updated_at = GETUTCDATE(), updated_by = ? WHERE flag_key = ?",
            (is_enabled, g.current_user_id, flag_key),
        )
        if cursor.rowcount == 0:
            raise NotFoundError("Feature flag")
        txn.commit()

    audit_log("feature_flag.toggled", resource_type="feature_flag", resource_id=flag_key,
              details={"is_enabled": is_enabled}, actor_id=g.current_user_id)
    return success_response(message=f"Flag '{flag_key}' {'enabled' if is_enabled else 'disabled'}.")


# ──────────────────────────────────────────────
# RBAC: Roles & Permissions
# ──────────────────────────────────────────────

roles_bp = Blueprint("roles", __name__, url_prefix="/api/v1/admin/roles")


@roles_bp.route("", methods=["GET"])
@require_permissions("settings.read")
def list_roles():
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT r.id, r.name, r.description, r.is_system,
                   (SELECT COUNT(*) FROM user_roles ur WHERE ur.role_id = r.id) AS user_count
            FROM roles r ORDER BY r.name
            """
        )
        columns = [desc[0] for desc in cursor.description]
        roles = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return success_response(data=roles)


@roles_bp.route("/<role_id>/permissions", methods=["GET"])
@require_permissions("settings.read")
def get_role_permissions(role_id):
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.id, p.name, p.description,
                   CASE WHEN rp.permission_id IS NOT NULL THEN 1 ELSE 0 END AS assigned
            FROM permissions p
            LEFT JOIN role_permissions rp ON p.id = rp.permission_id AND rp.role_id = ?
            ORDER BY p.name
            """,
            (role_id,),
        )
        columns = [desc[0] for desc in cursor.description]
        perms = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return success_response(data=perms)


@roles_bp.route("/<role_id>/permissions", methods=["PUT"])
@require_permissions("settings.write")
def set_role_permissions(role_id):
    """Replace all permissions for a role."""
    data = request.get_json(silent=True) or {}
    permission_ids = data.get("permission_ids", [])

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute("DELETE FROM role_permissions WHERE role_id = ?", (role_id,))
        for pid in permission_ids:
            cursor.execute(
                "INSERT INTO role_permissions (role_id, permission_id) VALUES (?, ?)",
                (role_id, pid),
            )
        txn.commit()

    audit_log("role.permissions_updated", resource_type="role", resource_id=str(role_id),
              details={"permission_count": len(permission_ids)}, actor_id=g.current_user_id)
    return success_response(message="Permissions updated.")


# ──────────────────────────────────────────────
# Staff Management
# ──────────────────────────────────────────────

staff_bp = Blueprint("staff", __name__, url_prefix="/api/v1/admin/staff")


@staff_bp.route("", methods=["GET"])
@require_permissions("staff.read")
def list_staff():
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id, u.full_name, u.first_name, u.last_name, u.email, u.is_active, u.created_at, u.last_login_at,
                   STRING_AGG(r.name, ', ') AS roles
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            WHERE r.name != 'customer'
            GROUP BY u.id, u.full_name, u.first_name, u.last_name, u.email, u.is_active, u.created_at, u.last_login_at
            ORDER BY u.full_name
            """
        )
        columns = [desc[0] for desc in cursor.description]
        staff = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return success_response(data=staff)


@staff_bp.route("/<user_id>/roles", methods=["PUT"])
@require_permissions("staff.write")
def assign_roles(user_id):
    """Assign roles to a staff member."""
    data = request.get_json(silent=True) or {}
    role_ids = data.get("role_ids", [])

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute("DELETE FROM user_roles WHERE user_id = ?", (user_id,))
        for rid in role_ids:
            cursor.execute(
                "INSERT INTO user_roles (user_id, role_id, assigned_at) VALUES (?, ?, GETUTCDATE())",
                (user_id, rid),
            )
        txn.commit()

    audit_log("staff.roles_updated", resource_type="user", resource_id=user_id,
              details={"role_count": len(role_ids)}, actor_id=g.current_user_id)
    return success_response(message="Roles updated.")


@staff_bp.route("/<user_id>/deactivate", methods=["POST"])
@require_permissions("staff.write")
def deactivate_staff(user_id):
    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute("UPDATE users SET is_active = 0, updated_at = GETUTCDATE() WHERE id = ?", (user_id,))
        txn.commit()
    audit_log("staff.deactivated", resource_type="user", resource_id=user_id,
              actor_id=g.current_user_id)
    return success_response(message="Staff member deactivated.")


# ──────────────────────────────────────────────
# Audit Log Viewer
# ──────────────────────────────────────────────

audit_bp = Blueprint("audit_logs", __name__, url_prefix="/api/v1/admin/audit-logs")


@audit_bp.route("", methods=["GET"])
@require_permissions("audit.read")
def list_audit_logs():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)
    action = request.args.get("action")
    actor_id = request.args.get("actor_id")
    resource_type = request.args.get("resource_type")

    base = "FROM audit_logs WHERE 1=1"
    params = []

    if action:
        base += " AND action LIKE ?"
        params.append(f"%{action}%")
    if actor_id:
        base += " AND actor_id = ?"
        params.append(actor_id)
    if resource_type:
        base += " AND resource_type = ?"
        params.append(resource_type)

    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) {base}", params)
        total = cursor.fetchone()[0]

        query = paginate_query(
            f"SELECT * {base} ORDER BY timestamp DESC", page, per_page
        )
        cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        items = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return paginated_response(data=items, total=total, page=page, limit=per_page)
