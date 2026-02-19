"""
MakeinWood — Order Repository
Data access layer for orders.
"""
import json
import uuid
import structlog
from common.transaction import ReadOnlyConnection
from common.security import generate_order_number

logger = structlog.get_logger(__name__)


class OrderRepository:
    """Data access for orders."""

    def find_all(self, page=1, limit=20, customer_id=None, status=None, channel=None, date_from=None, date_to=None):
        """List orders with filters."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            conditions = []
            params = []

            if customer_id:
                conditions.append("o.customer_id = ?")
                params.append(customer_id)
            if status:
                conditions.append("o.status = ?")
                params.append(status)
            if channel:
                conditions.append("o.source_channel = ?")
                params.append(channel)
            if date_from:
                conditions.append("o.created_at >= ?")
                params.append(date_from)
            if date_to:
                conditions.append("o.created_at <= ?")
                params.append(date_to)

            where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            cursor.execute(f"SELECT COUNT(*) FROM orders o {where}", params)
            total = cursor.fetchone()[0]

            offset = (page - 1) * limit
            cursor.execute(
                f"""
                SELECT o.id, o.order_number, o.customer_id, o.status, o.subtotal,
                       o.discount_total, o.shipping_total, o.tax_total, o.total,
                       o.currency, o.payment_status, o.fulfillment_status,
                       o.source_channel, o.is_draft, o.created_at,
                       u.first_name + ' ' + u.last_name AS customer_name,
                       u.email AS customer_email
                FROM orders o
                LEFT JOIN users u ON o.customer_id = u.id
                {where}
                ORDER BY o.created_at DESC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """,
                (*params, offset, limit),
            )
            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return {"items": rows, "total": total, "page": page, "limit": limit}

    def find_by_id(self, order_id: str) -> dict:
        """Get full order details."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT o.*, 
                       u.first_name + ' ' + u.last_name AS customer_name, u.email AS customer_email
                FROM orders o
                LEFT JOIN users u ON o.customer_id = u.id
                WHERE o.id = ?
                """,
                (order_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            columns = [desc[0] for desc in cursor.description]
            order = dict(zip(columns, row))

            # Load items
            cursor.execute(
                """
                SELECT oi.*, p.name AS product_name
                FROM order_items oi
                LEFT JOIN products p ON oi.product_id = p.id
                WHERE oi.order_id = ?
                """,
                (order_id,),
            )
            order["items"] = [dict(zip([d[0] for d in cursor.description], r)) for r in cursor.fetchall()]

            # Load payments
            cursor.execute("SELECT * FROM payments WHERE order_id = ?", (order_id,))
            order["payments"] = [dict(zip([d[0] for d in cursor.description], r)) for r in cursor.fetchall()]

            return order

    def create(self, customer_id, items, address_id, totals, currency, payment_method, source_channel, idempotency_key, txn) -> str:
        """Create an order with items within a transaction."""
        order_id = str(uuid.uuid4())
        order_number = generate_order_number()

        cursor = txn.cursor()
        cursor.execute(
            """
            INSERT INTO orders 
                (id, order_number, customer_id, status, subtotal, discount_total,
                 shipping_total, tax_total, total, currency, payment_status,
                 fulfillment_status, shipping_address_id, source_channel,
                 idempotency_key, placed_at, created_at, updated_at)
            VALUES (?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, 'unpaid', 'unfulfilled',
                    ?, ?, ?, GETUTCDATE(), GETUTCDATE(), GETUTCDATE())
            """,
            (
                order_id, order_number, customer_id,
                totals["subtotal"], totals.get("discount", 0),
                totals.get("shipping", 0), totals.get("tax", 0), totals["total"],
                currency, address_id, source_channel, idempotency_key,
            ),
        )

        # Insert items
        for item in items:
            item_id = str(uuid.uuid4())
            cursor.execute(
                """
                INSERT INTO order_items 
                    (id, order_id, product_id, variant_id, name, sku, quantity,
                     unit_price, discount, tax, total)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    order_id, item["product_id"], item.get("variant_id"),
                    item["name"], item.get("sku"), item["quantity"],
                    item["unit_price"], item.get("discount", 0),
                    item.get("tax", 0), item["total"],
                ),
            )

        return order_id

    def update_status(self, order_id: str, status: str, txn):
        """Update order status."""
        cursor = txn.cursor()

        timestamp_field = {
            "shipped": ", shipped_at = GETUTCDATE()",
            "delivered": ", delivered_at = GETUTCDATE()",
            "cancelled": ", cancelled_at = GETUTCDATE()",
        }.get(status, "")

        cursor.execute(
            f"UPDATE orders SET status = ?, updated_at = GETUTCDATE(){timestamp_field} WHERE id = ?",
            (status, order_id),
        )

    def update_payment_status(self, order_id: str, payment_status: str, txn):
        """Update order payment status."""
        cursor = txn.cursor()
        cursor.execute(
            "UPDATE orders SET payment_status = ?, updated_at = GETUTCDATE() WHERE id = ?",
            (payment_status, order_id),
        )
