"""
MakeinWood — Product Controllers (Blueprints)
REST endpoints for products (admin + storefront).
"""
import os
import uuid
import re
from flask import Blueprint, request, g
from werkzeug.utils import secure_filename
from products.services import ProductService
from auth.decorators import require_auth, require_permissions, optional_auth
from common.validators import validate_request, ProductCreateSchema, ProductUpdateSchema, PaginationSchema
from common.responses import success_response, paginated_response
from common.exceptions import ValidationError

# ── Storefront (public) ──
products_bp = Blueprint("products", __name__, url_prefix="/api/v1/products")
product_service = ProductService()


@products_bp.route("", methods=["GET"])
@optional_auth
def list_products():
    """List active products (storefront)."""
    pagination_input = {}
    page = request.args.get("page", type=int)
    limit = request.args.get("limit", type=int)
    per_page = request.args.get("per_page", type=int)
    sort = request.args.get("sort")
    order = request.args.get("order")

    if page is not None:
        pagination_input["page"] = page
    if limit is not None:
        pagination_input["limit"] = limit
    elif per_page is not None:
        pagination_input["limit"] = per_page
    if sort:
        pagination_input["sort"] = sort
    if order:
        pagination_input["order"] = order

    pagination = validate_request(PaginationSchema, pagination_input)
    category_raw = request.args.get("category", "")
    category_id = int(category_raw) if category_raw.isdigit() else None
    category_slug = category_raw if category_raw and not category_raw.isdigit() else None

    price_min_raw = request.args.get("price_min")
    price_max_raw = request.args.get("price_max")
    min_price = float(price_min_raw) if price_min_raw and price_min_raw.replace('.', '', 1).isdigit() else None
    max_price = float(price_max_raw) if price_max_raw and price_max_raw.replace('.', '', 1).isdigit() else None

    product_ids = []
    product_ids_raw = request.args.get("product_ids", "")
    if product_ids_raw:
        uuid_pattern = re.compile(r"^[0-9a-fA-F-]{32,36}$")
        parsed_ids = [item.strip() for item in product_ids_raw.split(",") if item.strip()]
        for item in parsed_ids[:50]:
            if uuid_pattern.match(item):
                product_ids.append(item)

    result = product_service.list_products(
        page=pagination["page"],
        limit=pagination["limit"],
        status="active",
        category_id=category_id,
        category_slug=category_slug,
        product_ids=product_ids,
        search=request.args.get("search"),
        min_price=min_price,
        max_price=max_price,
        sort=request.args.get("sort", "created_at"),
        order=request.args.get("order", "desc"),
    )
    return paginated_response(
        data=result["items"],
        total=result["total"],
        page=result["page"],
        limit=result["limit"],
    )


@products_bp.route("/<slug>", methods=["GET"])
@optional_auth
def get_product(slug):
    """Get a product by slug (storefront)."""
    product = product_service.get_product_by_slug(slug)
    return success_response(data=product)


@products_bp.route("/categories", methods=["GET"])
def list_categories():
    """List active categories with images for promo display (storefront)."""
    categories = product_service.list_categories()
    return success_response(data=categories)


# ── Admin ──
admin_products_bp = Blueprint("admin_products", __name__, url_prefix="/api/v1/admin/products")
MAX_PRODUCT_IMAGES = 5
UPLOAD_FOLDER = os.path.join(os.getcwd(), "static", "images", "products")
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

def allowed_product_file(filename: str) -> bool:
    return bool(
        filename
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS
    )


@admin_products_bp.route("", methods=["GET"])
@require_permissions("products.view")
def admin_list_products():
    """List all products (admin)."""
    pagination_input = {}
    page = request.args.get("page", type=int)
    limit = request.args.get("limit", type=int)
    per_page = request.args.get("per_page", type=int)
    sort = request.args.get("sort")
    order = request.args.get("order")

    if page is not None:
        pagination_input["page"] = page
    if limit is not None:
        pagination_input["limit"] = limit
    elif per_page is not None:
        pagination_input["limit"] = per_page
    if sort:
        pagination_input["sort"] = sort
    if order:
        pagination_input["order"] = order

    pagination = validate_request(PaginationSchema, pagination_input)
    result = product_service.list_products(
        page=pagination["page"],
        limit=pagination["limit"],
        status=request.args.get("status"),
        category_id=request.args.get("category", type=int),
        search=request.args.get("search"),
        sort=request.args.get("sort", "created_at"),
        order=request.args.get("order", "desc"),
    )
    return paginated_response(
        data=result["items"],
        total=result["total"],
        page=result["page"],
        limit=result["limit"],
    )


@admin_products_bp.route("", methods=["POST"])
@require_permissions("products.create")
def admin_create_product():
    """Create a new product."""
    data = validate_request(ProductCreateSchema, request.get_json(silent=True) or {})
    product = product_service.create_product(data, actor_id=g.current_user_id)
    return success_response(data=product, message="Product created.", status_code=201)


@admin_products_bp.route("/groups", methods=["GET"])
@require_permissions("products.view")
def admin_list_groups():
    """Distinct variant group names for the modal autocomplete."""
    return success_response(data=product_service.list_groups())


@admin_products_bp.route("/stats", methods=["GET"])
@require_permissions("products.view")
def admin_product_stats():
    """Get product stat counts for dashboard cards."""
    from common.transaction import ReadOnlyConnection
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                SUM(CASE WHEN status='active'   THEN 1 ELSE 0 END) AS active_count,
                SUM(CASE WHEN status='draft'    THEN 1 ELSE 0 END) AS draft_count,
                SUM(CASE WHEN status='archived' THEN 1 ELSE 0 END) AS archived_count,
                COUNT(*) AS total,
                SUM(CASE WHEN stock_quantity <= 5 AND status='active' THEN 1 ELSE 0 END) AS low_stock,
                SUM(CASE WHEN sku IS NOT NULL AND sku <> '' THEN 1 ELSE 0 END) AS total_skus
            FROM products
        """)
        row = cursor.fetchone()
        cols = [d[0] for d in cursor.description]
        stats = dict(zip(cols, row)) if row else {}
    return success_response(data=stats)


@admin_products_bp.route("/<product_id>", methods=["GET"])
@require_permissions("products.view")
def admin_get_product(product_id):
    """Get a single product (admin)."""
    product = product_service.get_product(product_id)
    return success_response(data=product)


@admin_products_bp.route("/<product_id>", methods=["PUT"])
@require_permissions("products.edit")
def admin_update_product(product_id):
    """Update a product."""
    data = validate_request(ProductUpdateSchema, request.get_json(silent=True) or {})
    product = product_service.update_product(product_id, data, actor_id=g.current_user_id)
    return success_response(data=product, message="Product updated.")


@admin_products_bp.route("/<product_id>", methods=["DELETE"])
@require_permissions("products.delete")
def admin_delete_product(product_id):
    """Archive a product."""
    product_service.delete_product(product_id, actor_id=g.current_user_id)
    return success_response(message="Product archived.")


@admin_products_bp.route("/uploads", methods=["POST"])
@require_permissions("products.create")
def admin_upload_product_images():
    """Upload up to 5 product images and return URLs."""

    if 'files' not in request.files:
        raise ValidationError("No files provided")

    files = request.files.getlist('files')
    if not files:
        raise ValidationError("No files provided")

    if len(files) > MAX_PRODUCT_IMAGES:
        raise ValidationError(f"Maximum {MAX_PRODUCT_IMAGES} images allowed")

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    saved_urls = []

    for file in files:
        filename = getattr(file, 'filename', '')
        if not filename or not allowed_product_file(filename):
            continue

        unique_name = f"product_{uuid.uuid4().hex}{os.path.splitext(filename)[1]}"
        filepath = os.path.join(UPLOAD_FOLDER, unique_name)
        file.save(filepath)
        saved_urls.append(f"/static/images/products/{unique_name}")

    if not saved_urls:
        raise ValidationError("No valid files uploaded")

    return success_response(data={"image_urls": saved_urls}, message="Images uploaded.")
