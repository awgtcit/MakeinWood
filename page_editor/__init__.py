"""
MakeinWood — Page Content Editor Module
Admin interface for managing homepage content, hero images, and page sections.
"""
import uuid
import os
import structlog
from flask import Blueprint, request, g
from werkzeug.utils import secure_filename
from common.transaction import TransactionManager, ReadOnlyConnection
from common.responses import success_response, error_response
from common.exceptions import NotFoundError, ValidationError
from common.audit import audit_log
from auth.decorators import require_permissions

logger = structlog.get_logger(__name__)

page_editor_bp = Blueprint("page_editor", __name__, url_prefix="/api/v1/admin/page-editor")

# Public blueprint for frontend access (no auth required)
page_editor_public_bp = Blueprint("page_editor_public", __name__, url_prefix="/api/v1/page-content")

UPLOAD_FOLDER = 'static/images'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'webm', 'ogg', 'mov'}
VIDEO_EXTENSIONS = {'mp4', 'webm', 'ogg', 'mov'}
MAX_IMAGES = 5

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ──────────────────────────────────────────────
# Hero Images Management
# ──────────────────────────────────────────────

@page_editor_bp.route("/hero-images", methods=["GET"])
@require_permissions("cms.view")
def get_hero_images():
    """Get all hero images."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, image_url, top_image_url, title, subtitle, button_text, button_link,
                   sort_order, is_active, created_at, updated_at
            FROM hero_images
            ORDER BY sort_order ASC, created_at DESC
        """)
        columns = [desc[0] for desc in cursor.description]
        images = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return success_response(data=images)


@page_editor_bp.route("/hero-images", methods=["POST"])
@require_permissions("cms.update")
def create_hero_image():
    """Upload and create a new hero image."""
    data = request.get_json(silent=True) or {}

    # Validate required fields
    if not data.get("image_url"):
        raise ValidationError("image_url is required")

    # Check max images limit
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor .execute("SELECT COUNT(*) FROM hero_images WHERE is_active = 1")
        count = cursor.fetchone()[0]
        if count >= MAX_IMAGES:
            raise ValidationError(f"Maximum {MAX_IMAGES} hero images allowed")

    with TransactionManager() as txn:
        cursor = txn.cursor()
        image_id = str(uuid.uuid4())

        cursor.execute("""
            INSERT INTO hero_images (id, image_url, title, subtitle, button_text,
                                    button_link, sort_order, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
        """, (
            image_id,
            data["image_url"],
            data.get("title", ""),
            data.get("subtitle", ""),
            data.get("button_text", ""),
            data.get("button_link", ""),
            data.get("sort_order", 0),
            data.get("is_active", 1)
        ))

        audit_log(
            action="hero_image.create",
            resource_type="hero_image",
            resource_id=image_id,
            details={"image_url": data["image_url"]},
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("hero_image_created", image_id=image_id)
    return success_response(data={"id": image_id}, message="Hero image created successfully")


@page_editor_bp.route("/hero-images/<image_id>", methods=["PATCH"])
@require_permissions("cms.update")
def update_hero_image(image_id):
    """Update hero image details."""
    data = request.get_json(silent=True) or {}

    allowed_fields = {"title", "subtitle", "button_text", "button_link", "sort_order", "is_active", "image_url", "top_image_url"}
    updates = {k: v for k, v in data.items() if k in allowed_fields}

    if not updates:
        raise ValidationError("No valid fields to update")

    # Validate URL fields: must be a local /static/ path or an absolute https:// URL
    for url_field in ("image_url", "top_image_url"):
        if url_field in updates:
            url_val = updates[url_field]
            if url_val is None:
                continue  # allow clearing top_image_url
            if not isinstance(url_val, str):
                raise ValidationError(f"{url_field} must be a string")
            if not (url_val.startswith("/static/images/") or url_val.startswith("/static/videos/") or url_val.startswith("https://")):
                raise ValidationError(f"{url_field} must start with /static/images/, /static/videos/, or https://")

    with TransactionManager() as txn:
        cursor = txn.cursor()

        # Check if exists
        cursor.execute("SELECT id FROM hero_images WHERE id = ?", (image_id,))
        if not cursor.fetchone():
            raise NotFoundError("Hero image not found")

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        params = list(updates.values()) + [image_id]
        cursor.execute(f"""
            UPDATE hero_images
            SET {set_clause}, updated_at = GETUTCDATE()
            WHERE id = ?
        """, params)

        audit_log(
            action="hero_image.update",
            resource_type="hero_image",
            resource_id=image_id,
            details=updates,
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("hero_image_updated", image_id=image_id)
    return success_response(message="Hero image updated successfully")


@page_editor_bp.route("/hero-images/<image_id>", methods=["DELETE"])
@require_permissions("cms.update")
def delete_hero_image(image_id):
    """Delete a hero image."""
    with TransactionManager() as txn:
        cursor = txn.cursor()

        # Check if exists
        cursor.execute("SELECT id FROM hero_images WHERE id = ?", (image_id,))
        if not cursor.fetchone():
            raise NotFoundError("Hero image not found")

        cursor.execute("DELETE FROM hero_images WHERE id = ?", (image_id,))

        audit_log(
            action="hero_image.delete",
            resource_type="hero_image",
            resource_id=image_id,
            details={},
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("hero_image_deleted", image_id=image_id)
    return success_response(message="Hero image deleted successfully")


# ──────────────────────────────────────────────
# Image Upload
# ──────────────────────────────────────────────

@page_editor_bp.route("/upload", methods=["POST"])
@require_permissions("cms.update")
def upload_images():
    """Upload images and optionally create DB records atomically.

    Form fields:
        files: multipart file(s) - required
        image_type: 'hero' | 'category' | omit for raw upload
        category_name: required when image_type='category'
        title, subtitle, button_text, button_link: optional hero fields
    """
    if 'files' not in request.files:
        raise ValidationError("No files provided")

    files = request.files.getlist('files')
    image_type = request.form.get('image_type', '')  # hero, category, or empty
    category_name = request.form.get('category_name', '')

    if len(files) > MAX_IMAGES:
        raise ValidationError(f"Maximum {MAX_IMAGES} files allowed")

    # For hero uploads, enforce the 5-image limit
    if image_type == 'hero':
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM hero_images WHERE is_active = 1")
            current_count = cursor.fetchone()[0]
            if current_count + len(files) > MAX_IMAGES:
                raise ValidationError(
                    f"Maximum {MAX_IMAGES} hero images allowed. "
                    f"Currently: {current_count}, trying to add: {len(files)}"
                )

    if image_type == 'category' and not category_name:
        raise ValidationError("category_name is required for category uploads")

    # Ensure upload folder exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    uploaded = []

    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            name, ext = os.path.splitext(filename)
            unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"

            filepath = os.path.join(UPLOAD_FOLDER, unique_filename)
            file.save(filepath)

            url = f"/static/images/{unique_filename}"
            logger.info("image_uploaded", filename=unique_filename, user_id=g.current_user_id)

            # Create DB record atomically if image_type specified
            record_id = str(uuid.uuid4())

            if image_type == 'hero':
                with TransactionManager() as txn:
                    cursor = txn.cursor()
                    # Get next sort_order
                    cursor.execute("SELECT ISNULL(MAX(sort_order), -1) + 1 FROM hero_images")
                    next_order = cursor.fetchone()[0]

                    cursor.execute("""
                        INSERT INTO hero_images (id, image_url, title, subtitle, button_text,
                                                button_link, sort_order, is_active, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 1, GETUTCDATE(), GETUTCDATE())
                    """, (
                        record_id, url,
                        request.form.get('title', ''),
                        request.form.get('subtitle', ''),
                        request.form.get('button_text', 'Shop Collection'),
                        request.form.get('button_link', '/shop'),
                        next_order
                    ))
                    audit_log(
                        action="hero_image.create",
                        resource_type="hero_image",
                        resource_id=record_id,
                        details={"image_url": url, "source": "upload"},
                        actor_id=g.current_user_id
                    )
                    txn.commit()
                uploaded.append({"id": record_id, "image_url": url, "type": "hero"})

            elif image_type == 'category':
                with TransactionManager() as txn:
                    cursor = txn.cursor()
                    cursor.execute("""
                        INSERT INTO category_images (id, category_name, image_url,
                                                     created_at, updated_at)
                        VALUES (?, ?, ?, GETUTCDATE(), GETUTCDATE())
                    """, (record_id, category_name, url))
                    audit_log(
                        action="category_image.create",
                        resource_type="category_image",
                        resource_id=record_id,
                        details={"category_name": category_name, "image_url": url},
                        actor_id=g.current_user_id
                    )
                    txn.commit()
                uploaded.append({"id": record_id, "image_url": url, "type": "category",
                                 "category_name": category_name})
            else:
                # Raw upload — just return URLs, no DB record
                uploaded.append({"image_url": url})

    if not uploaded:
        raise ValidationError("No valid images uploaded")

    return success_response(
        data={"images": uploaded, "urls": [u["image_url"] for u in uploaded]},
        message=f"{len(uploaded)} image(s) uploaded successfully"
    )


# ──────────────────────────────────────────────
# Page Sections Management
# ──────────────────────────────────────────────

@page_editor_bp.route("/sections/<page_name>", methods=["GET"])
@require_permissions("cms.view")
def get_page_sections(page_name):
    """Get all sections for a specific page."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, section_key, content_type, content_value, is_active, sort_order
            FROM page_sections
            WHERE page_name = ? AND is_active = 1
            ORDER BY sort_order ASC
        """, (page_name,))
        columns = [desc[0] for desc in cursor.description]
        sections = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return success_response(data=sections)


@page_editor_bp.route("/sections/<page_name>/<section_key>", methods=["PATCH"])
@require_permissions("cms.update")
def update_page_section(page_name, section_key):
    """Update a specific page section."""
    data = request.get_json(silent=True) or {}

    if "content_value" not in data:
        raise ValidationError("content_value is required")

    with TransactionManager() as txn:
        cursor = txn.cursor()

        # Check if exists
        cursor.execute("""
            SELECT id FROM page_sections
            WHERE page_name = ? AND section_key = ?
        """, (page_name, section_key))

        if not cursor.fetchone():
            # Create if doesn't exist
            section_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO page_sections (id, page_name, section_key, content_type,
                                          content_value, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, GETUTCDATE(), GETUTCDATE())
            """, (
                section_id,
                page_name,
                section_key,
                data.get("content_type", "text"),
                data["content_value"]
            ))
        else:
            # Update existing
            cursor.execute("""
                UPDATE page_sections
                SET content_value = ?, updated_at = GETUTCDATE()
                WHERE page_name = ? AND section_key = ?
            """, (data["content_value"], page_name, section_key))

        audit_log(
            action="page_section.update",
            resource_type="page_section",
            resource_id=f"{page_name}.{section_key}",
            details={"content_value": data["content_value"][:100]},
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("page_section_updated", page=page_name, section=section_key)
    return success_response(message="Section updated successfully")


# ──────────────────────────────────────────────
# Public Endpoints (No Auth Required)
# ──────────────────────────────────────────────

@page_editor_public_bp.route("/hero-images", methods=["GET"])
def get_public_hero_images():
    """Get active hero images for public display."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, image_url, top_image_url, title, subtitle, button_text, button_link, sort_order
            FROM hero_images
            WHERE is_active = 1
            ORDER BY sort_order ASC, created_at DESC
        """)
        columns = [desc[0] for desc in cursor.description]
        images = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return success_response(data=images)


@page_editor_public_bp.route("/sections/<page_name>", methods=["GET"])
def get_public_page_sections(page_name):
    """Get active sections for a specific page (public)."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT section_key, content_type, content_value
            FROM page_sections
            WHERE page_name = ? AND is_active = 1
            ORDER BY sort_order ASC
        """, (page_name,))
        columns = [desc[0] for desc in cursor.description]
        sections = [dict(zip(columns, row)) for row in cursor.fetchall()]

    # Convert to dict keyed by section_key for easier access
    sections_dict = {s["section_key"]: s["content_value"] for s in sections}

    return success_response(data=sections_dict)


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY IMAGES ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@page_editor_bp.route("/category-images", methods=["GET"])
@require_permissions("cms.view")
def get_category_images():
    """Get all category images grouped by category."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, category_name, image_url, icon_svg, background_gradient,
                   created_at, updated_at
            FROM category_images
            ORDER BY category_name, created_at DESC
        """)
        columns = [desc[0] for desc in cursor.description]
        images = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return success_response(data=images)


@page_editor_bp.route("/category-images", methods=["POST"])
@require_permissions("cms.update")
def create_category_image():
    """Create a new category image entry."""
    data = request.get_json()

    # Validation
    required_fields = ["category_name", "image_url"]
    for field in required_fields:
        if field not in data:
            raise ValidationError(f"Missing required field: {field}")

    image_id = str(uuid.uuid4())

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute("""
            INSERT INTO category_images (
                id, category_name, image_url, icon_svg, background_gradient,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
        """, (
            image_id,
            data["category_name"],
            data["image_url"],
            data.get("icon_svg"),
            data.get("background_gradient")
        ))

        audit_log(
            action="category_image.create",
            resource_type="category_image",
            resource_id=image_id,
            details={
                "category_name": data["category_name"],
                "image_url": data["image_url"]
            },
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("category_image_created", image_id=image_id, category=data["category_name"])
    return success_response(data={"id": image_id}, message="Category image created successfully")


@page_editor_bp.route("/category-images/<image_id>", methods=["DELETE"])
@require_permissions("cms.update")
def delete_category_image(image_id):
    """Delete a category image."""
    with TransactionManager() as txn:
        cursor = txn.cursor()

        # Check if exists
        cursor.execute("SELECT category_name FROM category_images WHERE id = ?", (image_id,))
        row = cursor.fetchone()
        if not row:
            raise NotFoundError("Category image not found")

        category_name = row[0]

        cursor.execute("DELETE FROM category_images WHERE id = ?", (image_id,))

        audit_log(
            action="category_image.delete",
            resource_type="category_image",
            resource_id=image_id,
            details={"category_name": category_name},
            actor_id=g.current_user_id
        )
        txn.commit()

    logger.info("category_image_deleted", image_id=image_id)
    return success_response(message="Category image deleted successfully")


@page_editor_public_bp.route("/category-images/<category_name>", methods=["GET"])
def get_category_images_public(category_name):
    """Get images for a specific category (public endpoint)."""
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, category_name, image_url, icon_svg, background_gradient
            FROM category_images
            WHERE category_name = ?
            ORDER BY created_at DESC
        """, (category_name,))
        columns = [desc[0] for desc in cursor.description]
        images = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return success_response(data=images)
