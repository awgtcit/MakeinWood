"""
MakeinWood — Customers Module
Customer profiles, addresses, wishlists, and admin CRM views.
"""
import uuid
import structlog
from flask import Blueprint, request, g
from common.transaction import TransactionManager, ReadOnlyConnection
from common.pagination import paginate_query
from common.responses import success_response, paginated_response
from common.exceptions import NotFoundError, ValidationError
from common.audit import audit_log
from auth.decorators import require_auth, require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Repository
# ──────────────────────────────────────────────

class CustomerRepository:
    def find_all(self, page=1, per_page=20, search=None):
        base = "FROM users u WHERE u.is_active = 1"
        params = []
        if search:
            base += " AND (u.full_name LIKE ? OR u.email LIKE ? OR u.phone LIKE ?)"
            term = f"%{search}%"
            params.extend([term, term, term])

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) {base}", params)
            total = cursor.fetchone()[0]

            query = f"""
                SELECT u.id, u.full_name, u.email, u.phone, u.is_active,
                       u.created_at, u.last_login_at,
                       (SELECT COUNT(*) FROM orders o WHERE o.customer_id = u.id) AS order_count,
                       (SELECT ISNULL(SUM(o2.total_amount), 0) FROM orders o2 WHERE o2.customer_id = u.id AND o2.payment_status = 'paid') AS lifetime_value
                {base} ORDER BY u.created_at DESC
            """
            query = paginate_query(query, page, per_page)
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            items = [dict(zip(columns, row)) for row in cursor.fetchall()]

        return {"data": items, "total": total, "page": page, "limit": per_page}

    def find_by_id(self, user_id):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT u.id, u.full_name, u.email, u.phone, u.is_active,
                       u.preferred_language, u.preferred_currency,
                       u.created_at, u.last_login_at
                FROM users u WHERE u.id = ?
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            columns = [desc[0] for desc in cursor.description]
            customer = dict(zip(columns, row))

            # Addresses
            cursor.execute(
                "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC",
                (user_id,),
            )
            addr_cols = [desc[0] for desc in cursor.description]
            customer["addresses"] = [dict(zip(addr_cols, r)) for r in cursor.fetchall()]

            return customer

    def get_addresses(self, user_id):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC", (user_id,))
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def add_address(self, user_id, data, cursor):
        addr_id = str(uuid.uuid4())
        is_default = data.get("is_default", False)
        if is_default:
            cursor.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        cursor.execute(
            """
            INSERT INTO addresses (id, user_id, label, full_name, phone, address_line1,
                                   address_line2, city, state, postal_code, country_code,
                                   is_default, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE())
            """,
            (
                addr_id, user_id, data.get("label", "Home"), data.get("full_name", ""),
                data.get("phone", ""), data["address_line1"], data.get("address_line2", ""),
                data["city"], data["state"], data["postal_code"],
                data.get("country_code", "IN"), is_default,
            ),
        )
        return addr_id

    def get_wishlist(self, user_id):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT w.id, w.product_id, p.name, p.base_price, p.currency,
                       (SELECT TOP 1 image_url FROM product_images pi WHERE pi.product_id = p.id AND pi.is_primary = 1) AS image
                FROM wishlists w
                JOIN products p ON w.product_id = p.id
                WHERE w.user_id = ?
                ORDER BY w.created_at DESC
                """,
                (user_id,),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def add_to_wishlist(self, user_id, product_id, cursor):
        wl_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO wishlists (id, user_id, product_id, created_at) VALUES (?, ?, ?, GETUTCDATE())",
            (wl_id, user_id, product_id),
        )
        return wl_id

    def remove_from_wishlist(self, user_id, product_id, cursor):
        cursor.execute("DELETE FROM wishlists WHERE user_id = ? AND product_id = ?", (user_id, product_id))


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

customers_bp = Blueprint("customers", __name__, url_prefix="/api/v1/customers")
admin_customers_bp = Blueprint("admin_customers", __name__, url_prefix="/api/v1/admin/customers")
repo = CustomerRepository()


# -- Customer self-service --

@customers_bp.route("/me", methods=["GET"])
@require_auth
def get_profile():
    customer = repo.find_by_id(g.current_user_id)
    if not customer:
        raise NotFoundError("Profile")
    return success_response(data=customer)


@customers_bp.route("/me", methods=["PATCH"])
@require_auth
def update_profile():
    data = request.get_json(silent=True) or {}
    allowed = {"full_name", "phone", "preferred_language", "preferred_currency"}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        raise ValidationError("No valid fields to update.")

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    params = list(updates.values()) + [g.current_user_id]

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(f"UPDATE users SET {set_clause}, updated_at = GETUTCDATE() WHERE id = ?", params)
        txn.commit()

    return success_response(message="Profile updated.")


@customers_bp.route("/me/addresses", methods=["GET"])
@require_auth
def list_addresses():
    addresses = repo.get_addresses(g.current_user_id)
    return success_response(data=addresses)


@customers_bp.route("/me/addresses", methods=["POST"])
@require_auth
def add_address():
    data = request.get_json(silent=True) or {}
    with TransactionManager() as txn:
        cursor = txn.cursor()
        addr_id = repo.add_address(g.current_user_id, data, cursor)
        txn.commit()
    return success_response(data={"id": addr_id}, message="Address added.", status_code=201)


@customers_bp.route("/me/wishlist", methods=["GET"])
@require_auth
def get_wishlist():
    items = repo.get_wishlist(g.current_user_id)
    return success_response(data=items)


@customers_bp.route("/me/wishlist", methods=["POST"])
@require_auth
def add_to_wishlist():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    if not product_id:
        raise ValidationError("product_id is required.")
    with TransactionManager() as txn:
        cursor = txn.cursor()
        repo.add_to_wishlist(g.current_user_id, product_id, cursor)
        txn.commit()
    return success_response(message="Added to wishlist.", status_code=201)


@customers_bp.route("/me/wishlist/<product_id>", methods=["DELETE"])
@require_auth
def remove_from_wishlist(product_id):
    with TransactionManager() as txn:
        cursor = txn.cursor()
        repo.remove_from_wishlist(g.current_user_id, product_id, cursor)
        txn.commit()
    return success_response(message="Removed from wishlist.")


# -- Admin CRM --

@admin_customers_bp.route("", methods=["GET"])
@require_permissions("customers.view")
def list_customers():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search")
    result = repo.find_all(page=page, search=search)
    return paginated_response(**result)


@admin_customers_bp.route("/<customer_id>", methods=["GET"])
@require_permissions("customers.view")
def get_customer(customer_id):
    customer = repo.find_by_id(customer_id)
    if not customer:
        raise NotFoundError("Customer")
    return success_response(data=customer)
