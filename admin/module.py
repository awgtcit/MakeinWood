"""
MakeinWood — Admin Settings Module
Store settings, RBAC management, feature flags, staff management, and audit log viewer.
"""
import uuid
import json
import structlog
import os
from datetime import datetime, timezone
from flask import Blueprint, request, g, current_app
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


def _parse_offer_datetime(raw_value):
    """Parse an offer datetime input and return normalized UTC ISO timestamp."""
    value = str(raw_value or "").strip()
    if not value:
        return ""

    candidate = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        raise ValidationError(f"Invalid offer datetime format: '{value}'")

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    else:
        parsed = parsed.astimezone(timezone.utc)
    return parsed.isoformat().replace("+00:00", "Z")


def _normalize_offer_cards_payload(raw_cards, actor_id):
    """Validate and normalize shop_offer_cards_json payload."""
    cards = raw_cards
    if isinstance(raw_cards, str):
        try:
            cards = json.loads(raw_cards)
        except json.JSONDecodeError:
            raise ValidationError("shop_offer_cards_json must be valid JSON.")

    if not isinstance(cards, list):
        raise ValidationError("shop_offer_cards_json must be a JSON array.")

    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    normalized = []

    for card in cards[:3]:
        if not isinstance(card, dict):
            continue

        seen = set()
        product_ids = []
        for pid in card.get("product_ids") or []:
            pid_str = str(pid or "").strip()
            if not pid_str or pid_str in seen:
                continue
            seen.add(pid_str)
            product_ids.append(pid_str)
        product_ids = product_ids[:50]

        try:
            discount_percent = int(str(card.get("discount_percent") or "0").replace("%", "").strip() or "0")
        except ValueError:
            raise ValidationError("discount_percent must be a number between 0 and 90.")

        if discount_percent < 0 or discount_percent > 90:
            raise ValidationError("discount_percent must be between 0 and 90.")

        raw_active = card.get("is_active", True)
        if isinstance(raw_active, str):
            is_active = raw_active.strip().lower() in {"1", "true", "yes", "active", "on"}
        else:
            is_active = bool(raw_active)
        start_at = _parse_offer_datetime(card.get("start_at"))
        end_at = _parse_offer_datetime(card.get("end_at"))
        if start_at and end_at and end_at <= start_at:
            raise ValidationError("Offer end_at must be later than start_at.")

        existing_created_by = str(card.get("created_by") or "").strip()
        existing_created_at = str(card.get("created_at") or "").strip()

        normalized.append({
            "title": str(card.get("title") or "").strip(),
            "subtitle": str(card.get("subtitle") or "").strip(),
            "badge": str(card.get("badge") or "").strip(),
            "button_label": str(card.get("button_label") or "Click to More").strip() or "Click to More",
            "bg_image_url": str(card.get("bg_image_url") or "").strip(),
            "product_ids": product_ids,
            "discount_percent": discount_percent,
            "start_at": start_at,
            "end_at": end_at,
            "is_active": is_active,
            "status": "active" if is_active else "inactive",
            "created_by": existing_created_by or str(actor_id or "system"),
            "created_at": existing_created_at or now_iso,
            "updated_by": str(actor_id or "system"),
            "updated_at": now_iso,
        })

    while len(normalized) < 3:
        normalized.append({
            "title": "",
            "subtitle": "",
            "badge": "",
            "button_label": "Click to More",
            "bg_image_url": "",
            "product_ids": [],
            "discount_percent": 0,
            "start_at": "",
            "end_at": "",
            "is_active": False,
            "status": "inactive",
            "created_by": str(actor_id or "system"),
            "created_at": now_iso,
            "updated_by": str(actor_id or "system"),
            "updated_at": now_iso,
        })

    return normalized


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
            safe_value = str(value)
            if key == "shop_offer_cards_json":
                normalized_cards = _normalize_offer_cards_payload(value, g.current_user_id)
                safe_value = json.dumps(normalized_cards)

            cursor.execute(
                """
                MERGE store_settings AS target
                USING (SELECT ? AS setting_key, ? AS setting_value) AS source
                ON target.setting_key = source.setting_key
                WHEN MATCHED THEN UPDATE SET setting_value = source.setting_value, updated_at = GETUTCDATE()
                WHEN NOT MATCHED THEN INSERT (setting_key, setting_value, created_at, updated_at)
                     VALUES (source.setting_key, source.setting_value, GETUTCDATE(), GETUTCDATE());
                """,
                (key, safe_value),
            )
        txn.commit()

    audit_log("settings.updated", resource_type="store_settings",
              details={"keys": list(data.keys())}, actor_id=g.current_user_id)
    return success_response(message="Settings updated.")


_VALID_HERO_PAGES = {"home", "shop", "about", "services", "contact"}
_ALLOWED_IMAGE_EXTS = {"jpg", "jpeg", "png", "webp"}
_MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MB


@settings_bp.route("/hero-image", methods=["POST"])
@require_permissions("settings.write")
def upload_hero_image():
    """Upload a background hero image for a storefront page."""
    page = (request.form.get("page") or "").strip().lower()
    if page not in _VALID_HERO_PAGES:
        raise ValidationError(f"Invalid page. Must be one of: {', '.join(sorted(_VALID_HERO_PAGES))}")

    file = request.files.get("image")
    if not file or file.filename == "":
        raise ValidationError("No image file provided.")

    ext = (file.filename.rsplit(".", 1)[-1] if "." in file.filename else "").lower()
    if ext not in _ALLOWED_IMAGE_EXTS:
        raise ValidationError(f"Invalid file type '{ext}'. Allowed: {', '.join(sorted(_ALLOWED_IMAGE_EXTS))}")

    mime = file.content_type or ""
    if not mime.startswith("image/"):
        raise ValidationError("Uploaded file does not appear to be an image.")

    data = file.read(_MAX_IMAGE_BYTES + 1)
    if len(data) > _MAX_IMAGE_BYTES:
        raise ValidationError("Image exceeds the 8 MB size limit.")

    heroes_dir = os.path.join(current_app.root_path, "static", "images", "heroes")
    os.makedirs(heroes_dir, exist_ok=True)
    filename = f"{page}_hero.{ext}"
    filepath = os.path.join(heroes_dir, filename)
    with open(filepath, "wb") as fh:
        fh.write(data)

    url = f"/static/images/heroes/{filename}"

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            """
            MERGE store_settings AS target
            USING (SELECT ? AS setting_key, ? AS setting_value) AS source
            ON target.setting_key = source.setting_key
            WHEN MATCHED THEN
                UPDATE SET setting_value = source.setting_value, updated_at = GETUTCDATE()
            WHEN NOT MATCHED THEN
                INSERT (setting_key, setting_value, created_at, updated_at)
                VALUES (source.setting_key, source.setting_value, GETUTCDATE(), GETUTCDATE());
            """,
            (f"hero_bg_{page}", url),
        )
        txn.commit()

    audit_log("hero_image.uploaded", resource_type="store_settings",
              details={"page": page, "url": url}, actor_id=g.current_user_id)
    return success_response(data={"page": page, "url": url}, message="Hero image updated.")


@settings_bp.route("/hero-image/<page>", methods=["DELETE"])
@require_permissions("settings.write")
def delete_hero_image(page):
    """Remove the hero background image for a storefront page."""
    page = page.strip().lower()
    if page not in _VALID_HERO_PAGES:
        raise ValidationError(f"Invalid page. Must be one of: {', '.join(sorted(_VALID_HERO_PAGES))}")

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            "UPDATE store_settings SET setting_value = '', updated_at = GETUTCDATE() "
            "WHERE setting_key = ?",
            (f"hero_bg_{page}",),
        )
        txn.commit()

    audit_log("hero_image.deleted", resource_type="store_settings",
              details={"page": page}, actor_id=g.current_user_id)
    return success_response(message=f"Hero image removed for '{page}'.")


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
