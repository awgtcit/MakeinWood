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

    def find_all(self, page=1, limit=20, status=None, category_id=None, category_slug=None,
                  product_ids=None, search=None, min_price=None, max_price=None,
                  sort="created_at", order="desc"):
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
            elif category_slug:
                conditions.append(
                    "EXISTS (SELECT 1 FROM product_categories pc "
                    "JOIN categories c ON c.id = pc.category_id "
                    "WHERE pc.product_id = p.id AND c.slug = ?)"
                )
                params.append(category_slug)
            if search:
                conditions.append("(p.name LIKE ? OR p.description LIKE ? OR p.tags LIKE ?)")
                search_term = f"%{search}%"
                params.extend([search_term, search_term, search_term])
            if min_price is not None:
                conditions.append("p.base_price >= ?")
                params.append(min_price)
            if max_price is not None:
                conditions.append("p.base_price <= ?")
                params.append(max_price)
            if product_ids:
                placeholders = ", ".join(["?"] * len(product_ids))
                conditions.append(f"p.id IN ({placeholders})")
                params.extend(product_ids)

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
                       p.seo_description, p.tags, p.metadata, p.variant_group,
                       p.created_at, p.updated_at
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

            # Load variants (active only, in display order)
            cursor.execute(
                """
                SELECT id, name, sku, barcode, price, compare_at_price, cost_price,
                       weight, quantity, option_values, image_url, is_active, sort_order
                FROM product_variants
                WHERE product_id = ? AND is_active = 1
                ORDER BY sort_order, name
                """,
                (product_id,),
            )
            variants = []
            for r in cursor.fetchall():
                v = dict(zip([d[0] for d in cursor.description], r))
                if v.get("option_values"):
                    try:
                        v["option_values"] = json.loads(v["option_values"])
                    except (ValueError, TypeError):
                        v["option_values"] = {}
                else:
                    v["option_values"] = {}
                variants.append(v)
            product["variants"] = variants

            # Linked "same kind" products: others sharing this variant_group.
            product["linked_products"] = []
            if product.get("variant_group"):
                cursor.execute(
                    """
                    SELECT p.id, p.name, p.slug, p.base_price, p.compare_at_price,
                           (SELECT TOP 1 url FROM product_images pi
                            WHERE pi.product_id = p.id AND pi.is_primary = 1) AS primary_image
                    FROM products p
                    WHERE p.variant_group = ? AND p.id <> ? AND p.status = 'active'
                    ORDER BY p.name
                    """,
                    (product["variant_group"], product_id),
                )
                product["linked_products"] = [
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
                 seo_description, tags, variant_group, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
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
                (data.get("variant_group") or None),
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
            "stock_quantity", "variant_group",
        ]

        for field in updatable:
            if field in data:
                set_clauses.append(f"{field} = ?")
                # empty group string clears the link, not stores ''
                params.append((data[field] or None) if field == "variant_group" else data[field])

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

    def sync_variants(self, product_id: str, variants: list, txn):
        """Upsert variants for a product.

        Existing variants (matched by id) are updated in place; new ones are
        inserted; variants no longer present are deactivated (is_active=0)
        rather than deleted, because inventory/order rows hold a FK to them.
        """
        if variants is None:
            return

        cursor = txn.cursor()
        cursor.execute("SELECT id FROM product_variants WHERE product_id = ?", (product_id,))
        existing_ids = {str(row[0]) for row in cursor.fetchall()}
        seen_ids = set()

        for index, v in enumerate(variants):
            option_values = v.get("option_values") or {}
            # Derive a readable name from option values when not supplied.
            name = (v.get("name") or " / ".join(str(x) for x in option_values.values() if x)).strip() or "Default"
            options_json = json.dumps(option_values)
            vid = str(v.get("id") or "")

            if vid and vid in existing_ids:
                seen_ids.add(vid)
                cursor.execute(
                    """
                    UPDATE product_variants
                    SET name = ?, sku = ?, price = ?, compare_at_price = ?,
                        quantity = ?, option_values = ?, image_url = ?,
                        is_active = 1, sort_order = ?
                    WHERE id = ? AND product_id = ?
                    """,
                    (
                        name, v.get("sku"), v.get("price"), v.get("compare_at_price"),
                        v.get("quantity", 0), options_json, (v.get("image_url") or None),
                        index, vid, product_id,
                    ),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO product_variants
                        (id, product_id, name, sku, price, compare_at_price,
                         quantity, option_values, image_url, is_active, sort_order, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, GETUTCDATE())
                    """,
                    (
                        str(uuid.uuid4()), product_id, name, v.get("sku"),
                        v.get("price"), v.get("compare_at_price"),
                        v.get("quantity", 0), options_json, (v.get("image_url") or None), index,
                    ),
                )

        # Deactivate variants that were removed in this edit.
        stale = existing_ids - seen_ids
        for vid in stale:
            cursor.execute(
                "UPDATE product_variants SET is_active = 0 WHERE id = ? AND product_id = ?",
                (vid, product_id),
            )

    def set_primary_image(self, product_id: str, primary_url: str, txn):
        """Promote a specific image URL to primary without changing the image set."""
        cursor = txn.cursor()
        cursor.execute(
            "UPDATE product_images SET is_primary = 0 WHERE product_id = ?",
            (product_id,),
        )
        cursor.execute(
            "UPDATE product_images SET is_primary = 1 WHERE product_id = ? AND url = ?",
            (product_id, primary_url),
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

    def _get_or_create_category_id(self, category_name: str, txn) -> int:
        """Return an existing category id or create a new active category."""
        cleaned_name = category_name.strip()
        if not cleaned_name:
            raise ValueError("Category name cannot be empty.")

        slug = self._generate_slug(cleaned_name)
        cursor = txn.cursor()
        cursor.execute(
            """
            SELECT TOP 1 id
            FROM categories
            WHERE slug = ? OR name COLLATE Latin1_General_CI_AS = ?
            """,
            (slug, cleaned_name),
        )
        row = cursor.fetchone()
        if row:
            return int(row[0])

        cursor.execute(
            """
            INSERT INTO categories (name, slug, is_active, sort_order, created_at)
            OUTPUT INSERTED.id
            VALUES (?, ?, 1, 0, GETUTCDATE())
            """,
            (cleaned_name, slug),
        )
        inserted = cursor.fetchone()
        if not inserted:
            raise ValueError("Failed to create category.")
        return int(inserted[0])

    def normalize_category_ids(self, data: dict, txn) -> list:
        """Combine selected category ids with an optional inline new category."""
        category_ids = []

        for raw_id in data.get("category_ids", []) or []:
            try:
                category_id = int(raw_id)
            except (TypeError, ValueError):
                continue
            if category_id not in category_ids:
                category_ids.append(category_id)

        new_category_name = (data.get("new_category_name") or "").strip()
        if new_category_name:
            category_id = self._get_or_create_category_id(new_category_name, txn)
            if category_id not in category_ids:
                category_ids.append(category_id)

        return category_ids

    def find_all_groups(self) -> list:
        """Distinct non-empty variant_group names (for the admin autocomplete)."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT variant_group FROM products "
                "WHERE variant_group IS NOT NULL AND variant_group <> '' "
                "ORDER BY variant_group"
            )
            return [row[0] for row in cursor.fetchall()]

    def find_all_categories(self) -> list:
        """Fetch all active categories with their primary images (ordered for display).

        Uses case-insensitive collation in join for index efficiency.

        Returns:
            List of category dicts with: id, name, slug, description, image (URL or None), sort_order, label.
        """
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT TOP 100
                    c.id,
                    c.name,
                    c.slug,
                    c.description,
                    COALESCE(ci.image_url, c.image_url) AS image_url,
                    c.sort_order
                FROM categories c
                LEFT JOIN (
                    SELECT category_name, image_url,
                           ROW_NUMBER() OVER (PARTITION BY category_name ORDER BY created_at DESC) AS rn
                    FROM category_images
                ) ci ON ci.category_name = c.name COLLATE Latin1_General_CI_AS AND ci.rn = 1
                WHERE c.is_active = 1
                ORDER BY c.sort_order ASC, c.name ASC
            """)

            categories = []
            for row in cursor.fetchall():
                categories.append({
                    'id': row[0],
                    'name': row[1],
                    'slug': row[2],
                    'description': row[3],
                    'image': row[4],  # May be None if no image uploaded
                    'sort_order': row[5],
                    'label': row[1]  # Alias for template compatibility
                })

            return categories
