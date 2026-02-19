"""
MakeinWood — Order Service Layer
Business logic for order creation, status management, refunds.
"""
import structlog
from orders.repository import OrderRepository
from common.transaction import TransactionManager
from common.audit import audit_log
from common.exceptions import NotFoundError, BusinessRuleViolation

logger = structlog.get_logger(__name__)


class OrderService:
    """Order business logic."""

    def __init__(self):
        self.repo = OrderRepository()

    def list_orders(self, page=1, limit=20, customer_id=None, status=None, channel=None):
        """List orders with filters."""
        return self.repo.find_all(page=page, limit=limit, customer_id=customer_id, status=status, channel=channel)

    def get_order(self, order_id: str) -> dict:
        """Get full order details."""
        order = self.repo.find_by_id(order_id)
        if not order:
            raise NotFoundError("Order", order_id)
        return order

    def create_order(self, customer_id, cart_items, address_id, totals, currency, payment_method, gateway, idempotency_key, source_channel="web") -> dict:
        """
        Create an order. Called after rules engine validation.
        This method coordinates: inventory reservation → order creation → payment initiation.
        """
        from products.repository import ProductRepository
        product_repo = ProductRepository()

        with TransactionManager() as txn:
            # Reserve inventory for each item
            for item in cart_items:
                if item.get("variant_id"):
                    product_repo.decrement_stock(
                        item["product_id"], item["variant_id"], item["quantity"], txn
                    )

            # Create order
            order_id = self.repo.create(
                customer_id=customer_id,
                items=cart_items,
                address_id=address_id,
                totals=totals,
                currency=currency,
                payment_method=payment_method,
                source_channel=source_channel,
                idempotency_key=idempotency_key,
                txn=txn,
            )

            txn.commit()

        audit_log(
            "order.created",
            resource_type="order",
            resource_id=order_id,
            details={"total": totals["total"], "currency": currency, "source": source_channel},
            actor_id=customer_id,
        )

        logger.info("order_created", order_id=order_id, total=totals["total"])
        return self.repo.find_by_id(order_id)

    def update_order_status(self, order_id: str, new_status: str, actor_id: str):
        """Update order status with validation."""
        order = self.repo.find_by_id(order_id)
        if not order:
            raise NotFoundError("Order", order_id)

        valid_transitions = {
            "pending": ["confirmed", "cancelled"],
            "confirmed": ["processing", "cancelled"],
            "processing": ["shipped", "cancelled"],
            "shipped": ["delivered", "returned"],
            "delivered": ["returned"],
        }

        current = order["status"]
        if new_status not in valid_transitions.get(current, []):
            raise BusinessRuleViolation(
                f"Cannot transition order from '{current}' to '{new_status}'.",
                rule="order_status_transition",
            )

        with TransactionManager() as txn:
            self.repo.update_status(order_id, new_status, txn)

            # If confirmed, update payment status
            if new_status == "confirmed":
                self.repo.update_payment_status(order_id, "paid", txn)

            txn.commit()

        audit_log(
            "order.status_changed",
            resource_type="order",
            resource_id=order_id,
            details={"from": current, "to": new_status},
            actor_id=actor_id,
        )

        logger.info("order_status_updated", order_id=order_id, from_status=current, to_status=new_status)
        return self.repo.find_by_id(order_id)

    def fulfill_order(self, order_id: str, tracking_number: str, carrier: str, actor_id: str):
        """Mark order as shipped with tracking info."""
        order = self.repo.find_by_id(order_id)
        if not order:
            raise NotFoundError("Order", order_id)

        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                """
                UPDATE orders 
                SET status = 'shipped', fulfillment_status = 'fulfilled',
                    tracking_number = ?, carrier = ?,
                    shipped_at = GETUTCDATE(), updated_at = GETUTCDATE()
                WHERE id = ?
                """,
                (tracking_number, carrier, order_id),
            )
            txn.commit()

        audit_log(
            "order.fulfilled",
            resource_type="order",
            resource_id=order_id,
            details={"tracking": tracking_number, "carrier": carrier},
            actor_id=actor_id,
        )

        return self.repo.find_by_id(order_id)
