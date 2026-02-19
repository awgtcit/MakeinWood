"""
MakeinWood — Product Repository
Data access layer for products (SQL Server).
"""
import json
import uuid
import structlog
from common.transaction import ReadOnlyConnection

logger = structlog.get_logger(__name__)


class ProductRepository:
    """Data access for products table."""
    MAX_PRODUCT_IMAGES = 5

    def find_all(self, page=1, limit=20, status=None, category_id=None, search=None, sort="created_at", order="desc"):
        """List products with filters, pagination."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            conditions = []
            params = []

            if status:
                conditions.append("p.status = ?")
                params.append(status)
            if category_id:
                conditions.append("EXISTS (SELECT 1 FROM product_categories pc WHERE pc.product_id = p.id AND pc.category_id = ?)")
                params.append(category_id)
            if search:
                conditions.append("(p.name LIKE ? OR p.description LIKE ? OR p.tags LIKE ?)")
                search_term = f"%{search}%"
                params.extend([search_term, search_term, search_term])

            where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            # Count
            cursor.execute(f"SELECT COUNT(*) FROM products p {where}", params)
            total = cursor.fetchone()[0]

            # Validate sort column
            allowed_sorts = {"created_at", "name", "base_price", "updated_at"}
            if sort not in allowed_sorts:
                sort = "created_at"
            order_dir = "DESC" if order == "desc" else "ASC"

            offset = (page - 1) * limit
            cursor.execute(
                f"""
                SELECT p.id, p.name, p.slug, p.description, p.product_type, p.status,
                       p.base_price, p.compare_at_price, p.currency, p.sku,
                       p.track_inventory, p.stock_quantity,
                       p.created_at, p.updated_at,
                       (SELECT TOP 1 url FROM product_images pi WHERE pi.product_id = p.id AND pi.is_primary = 1) as primary_image
                FROM products p
                {where}
                ORDER BY p.{sort} {order_dir}
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """,
                (*params, offset, limit),
            )
            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return {"items": rows, "total": total, "page": page, "limit": limit}

    def find_by_id(self, product_id: str) -> dict:
        """Get a single product by ID with all relations."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT p.id, p.name, p.slug, p.description, p.description_html,
                       p.ai_description, p.ai_description_approved, p.product_type,
                       p.status, p.base_price, p.compare_at_price, p.cost_price,
                       p.currency, p.sku, p.barcode, p.weight, p.weight_unit,
                      p.requires_shipping, p.track_inventory, p.stock_quantity, p.seo_title,
                       p.seo_description, p.tags, p.metadata, p.created_at, p.updated_at
                FROM products p
                WHERE p.id = ?
                """,
                (product_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None

            columns = [desc[0] for desc in cursor.description]
            product = dict(zip(columns, row))

            # Load images
            cursor.execute(
                "SELECT id, url, alt_text, sort_order, is_primary FROM product_images WHERE product_id = ? ORDER BY sort_order",
                (product_id,),
            )
            product["images"] = [
                dict(zip([d[0] for d in cursor.description], r)) for r in cursor.fetchall()
            ]

            # Load categories
            cursor.execute(
                """
                SELECT c.id, c.name, c.slug
                FROM categories c
                JOIN product_categories pc ON c.id = pc.category_id
                WHERE pc.product_id = ?
                """,
                (product_id,),
            )
            product["categories"] = [
                dict(zip([d[0] for d in cursor.description], r)) for r in cursor.fetchall()
            ]

            # Load variants
            cursor.execute(
                """
                SELECT id, sku, barcode, price, compare_at_price, cost_price,
                       weight, option_values, is_active
                FROM product_variants
                WHERE product_id = ?
                """,
                (product_id,),
            )
            product["variants"] = [
                dict(zip([d[0] for d in cursor.description], r)) for r in cursor.fetchall()
            ]

            return product

    def find_by_slug(self, slug: str) -> dict:
        """Get a product by its URL slug."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM products WHERE slug = ?", (slug,))
            row = cursor.fetchone()
            if not row:
                return None
            return self.find_by_id(str(row[0]))

    def create(self, data: dict, txn) -> str:
        """Create a product within a transaction. Returns product ID."""
        product_id = str(uuid.uuid4())
        slug = self._generate_slug(data["name"])

        cursor = txn.cursor()
        cursor.execute(
            """
            INSERT INTO products 
                (id, name, slug, description, product_type, status, base_price,
                 compare_at_price, cost_price, currency, sku, barcode, weight,
                 weight_unit, requires_shipping, track_inventory, stock_quantity, seo_title,
                 seo_description, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
            """,
            (
                product_id,
                data["name"],
                slug,
                data.get("description"),
                data.get("product_type", "physical"),
                data.get("status", "draft"),
                data.get("base_price"),
                data.get("compare_at_price"),
                data.get("cost_price"),
                data.get("currency", "USD"),
                data.get("sku"),
                data.get("barcode"),
                data.get("weight"),
                data.get("weight_unit", "kg"),
                data.get("requires_shipping", True),
                data.get("track_inventory", True),
                data.get("stock_quantity", 0),
                data.get("seo_title"),
                data.get("seo_description"),
                json.dumps(data.get("tags", [])),
            ),
        )

        # Assign categories
        for cat_id in data.get("category_ids", []):
            cursor.execute(
                "INSERT INTO product_categories (product_id, category_id) VALUES (?, ?)",
                (product_id, cat_id),
            )

        return product_id

    def update(self, product_id: str, data: dict, txn):
        """Update a product within a transaction."""
        set_clauses = []
        params = []

        updatable = [
            "name", "description", "base_price", "compare_at_price", "cost_price",
            "currency", "sku", "barcode", "weight", "weight_unit", "status",
            "seo_title", "seo_description", "requires_shipping", "track_inventory",
            "stock_quantity",
        ]

        for field in updatable:
            if field in data:
                set_clauses.append(f"{field} = ?")
                params.append(data[field])

        if "tags" in data:
            set_clauses.append("tags = ?")
            params.append(json.dumps(data["tags"]))

        if "name" in data:
            set_clauses.append("slug = ?")
            params.append(self._generate_slug(data["name"]))

        if not set_clauses:
            return

        set_clauses.append("updated_at = GETUTCDATE()")
        params.append(product_id)

        cursor = txn.cursor()
        cursor.execute(
            f"UPDATE products SET {', '.join(set_clauses)} WHERE id = ?",
            params,
        )

        # Update categories if provided
        if "category_ids" in data:
            cursor.execute("DELETE FROM product_categories WHERE product_id = ?", (product_id,))
            for cat_id in data["category_ids"]:
                cursor.execute(
                    "INSERT INTO product_categories (product_id, category_id) VALUES (?, ?)",
                    (product_id, cat_id),
                )

    def sync_images(self, product_id: str, image_urls: list, txn, replace_existing: bool = True):
        """Replace product images atomically while maintaining sort order."""
        if image_urls is None:
            return

        cursor = txn.cursor()
        if replace_existing:
            cursor.execute("DELETE FROM product_images WHERE product_id = ?", (product_id,))

        for index, url in enumerate(image_urls[: self.MAX_PRODUCT_IMAGES]):
            cursor.execute(
                "INSERT INTO product_images (id, product_id, url, sort_order, is_primary) VALUES (?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    product_id,
                    url,
                    index,
                    1 if index == 0 else 0,
                ),
            )

    def delete(self, product_id: str, txn):
        """Soft-delete (archive) a product."""
        cursor = txn.cursor()
        cursor.execute(
            "UPDATE products SET status = 'archived', updated_at = GETUTCDATE() WHERE id = ?",
            (product_id,),
        )

    def decrement_stock(self, product_id: str, variant_id: str, quantity: int, txn):
        """Decrement inventory for order placement."""
        cursor = txn.cursor()
        cursor.execute(
            """
            UPDATE inventory 
            SET quantity = quantity - ?, reserved = reserved + ?, updated_at = GETUTCDATE()
            WHERE variant_id = ? AND quantity >= ?
            """,
            (quantity, quantity, variant_id, quantity),
        )
        if cursor.rowcount == 0:
            from common.exceptions import BusinessRuleViolation
            raise BusinessRuleViolation(f"Insufficient stock for variant {variant_id}")

    def _generate_slug(self, name: str) -> str:
        """Generate a URL-safe slug from product name."""
        import re
        slug = name.lower().strip()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug).strip("-")
        return slug
