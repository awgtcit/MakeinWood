"""
MakeinWood — CMS Module
Manage storefront pages, banners, blog posts, FAQ, and static content.
"""
import uuid
import json
import structlog
from flask import Blueprint, request, g
from common.transaction import TransactionManager, ReadOnlyConnection
from common.pagination import paginate_query
from common.responses import success_response, paginated_response
from common.exceptions import NotFoundError, ValidationError
from common.audit import audit_log
from auth.decorators import require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Repository
# ──────────────────────────────────────────────

class CMSRepository:
    # --- Pages ---
    def get_pages(self, page=1, per_page=20, status=None):
        base = "FROM cms_pages WHERE 1=1"
        params = []
        if status:
            base += " AND status = ?"
            params.append(status)

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) {base}", params)
            total = cursor.fetchone()[0]
            query = paginate_query(f"SELECT * {base} ORDER BY updated_at DESC", page, per_page)
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            items = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return {"data": items, "total": total, "page": page, "limit": per_page}

    def get_page_by_slug(self, slug):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cms_pages WHERE slug = ? AND status = 'published'", (slug,))
            row = cursor.fetchone()
            if not row:
                return None
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))

    def create_page(self, data, cursor):
        page_id = str(uuid.uuid4())
        cursor.execute(
            """
            INSERT INTO cms_pages (id, title, slug, content, meta_title, meta_description,
                                   status, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
            """,
            (
                page_id, data["title"], data["slug"], data.get("content", ""),
                data.get("meta_title", data["title"]),
                data.get("meta_description", ""),
                data.get("status", "draft"),
                data.get("created_by"),
            ),
        )
        return page_id

    def update_page(self, page_id, data, cursor):
        allowed = {"title", "slug", "content", "meta_title", "meta_description", "status"}
        updates = {k: v for k, v in data.items() if k in allowed}
        if not updates:
            return
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        params = list(updates.values()) + [page_id]
        cursor.execute(f"UPDATE cms_pages SET {set_clause}, updated_at = GETUTCDATE() WHERE id = ?", params)

    # --- Banners ---
    def get_banners(self, active_only=False):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM banners"
            if active_only:
                query += " WHERE is_active = 1 AND (start_date IS NULL OR start_date <= GETUTCDATE()) AND (end_date IS NULL OR end_date >= GETUTCDATE())"
            query += " ORDER BY sort_order ASC"
            cursor.execute(query)
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def create_banner(self, data, cursor):
        banner_id = str(uuid.uuid4())
        cursor.execute(
            """
            INSERT INTO banners (id, title, subtitle, image_url, link_url, sort_order,
                                 is_active, start_date, end_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE())
            """,
            (
                banner_id, data["title"], data.get("subtitle", ""),
                data["image_url"], data.get("link_url", ""),
                data.get("sort_order", 0), data.get("is_active", True),
                data.get("start_date"), data.get("end_date"),
            ),
        )
        return banner_id

    # --- FAQ ---
    def get_faqs(self, category=None):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM faqs WHERE is_active = 1"
            params = []
            if category:
                query += " AND category = ?"
                params.append(category)
            query += " ORDER BY sort_order ASC"
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

# Public endpoints
cms_public_bp = Blueprint("cms_public", __name__, url_prefix="/api/v1/cms")

# Admin endpoints
cms_admin_bp = Blueprint("cms_admin", __name__, url_prefix="/api/v1/admin/cms")

cms_repo = CMSRepository()


# -- Public --
@cms_public_bp.route("/pages/<slug>", methods=["GET"])
def get_page(slug):
    page = cms_repo.get_page_by_slug(slug)
    if not page:
        raise NotFoundError("Page")
    return success_response(data=page)


@cms_public_bp.route("/banners", methods=["GET"])
def get_active_banners():
    banners = cms_repo.get_banners(active_only=True)
    return success_response(data=banners)


@cms_public_bp.route("/faqs", methods=["GET"])
def get_faqs():
    category = request.args.get("category")
    faqs = cms_repo.get_faqs(category)
    return success_response(data=faqs)


# -- Admin --
@cms_admin_bp.route("/pages", methods=["GET"])
@require_permissions("content.view")
def list_pages():
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status")
    result = cms_repo.get_pages(page=page, status=status)
    return paginated_response(**result)


@cms_admin_bp.route("/pages", methods=["POST"])
@require_permissions("content.create")
def create_page():
    data = request.get_json(silent=True) or {}
    data["created_by"] = g.current_user_id
    with TransactionManager() as txn:
        cursor = txn.cursor()
        page_id = cms_repo.create_page(data, cursor)
        txn.commit()
    audit_log("page.created", resource_type="cms_page", resource_id=page_id,
              details={"title": data["title"]}, actor_id=g.current_user_id)
    return success_response(data={"id": page_id}, message="Page created.", status_code=201)


@cms_admin_bp.route("/pages/<page_id>", methods=["PATCH"])
@require_permissions("content.update")
def update_page(page_id):
    data = request.get_json(silent=True) or {}
    with TransactionManager() as txn:
        cursor = txn.cursor()
        cms_repo.update_page(page_id, data, cursor)
        txn.commit()
    audit_log("page.updated", resource_type="cms_page", resource_id=page_id,
              actor_id=g.current_user_id)
    return success_response(message="Page updated.")


@cms_admin_bp.route("/banners", methods=["GET"])
@require_permissions("content.view")
def list_banners():
    banners = cms_repo.get_banners()
    return success_response(data=banners)


@cms_admin_bp.route("/banners", methods=["POST"])
@require_permissions("content.create")
def create_banner():
    data = request.get_json(silent=True) or {}
    with TransactionManager() as txn:
        cursor = txn.cursor()
        banner_id = cms_repo.create_banner(data, cursor)
        txn.commit()
    return success_response(data={"id": banner_id}, message="Banner created.", status_code=201)
