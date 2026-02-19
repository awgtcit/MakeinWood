"""
MakeinWood — Payment Service Layer
Orchestrates payment flows across gateways.
"""
import uuid
import structlog
from payments.gateways.base import GatewayRegistry
from common.transaction import TransactionManager
from common.audit import audit_log
from common.exceptions import PaymentError

logger = structlog.get_logger(__name__)


class PaymentService:
    """Payment business logic — gateway selection, payment creation, refund processing."""

    def create_payment(self, order_id: str, amount: float, currency: str, method: str, gateway_name: str, actor_id: str) -> dict:
        """Create a payment intent/order via the appropriate gateway."""
        try:
            gateway = GatewayRegistry.get(gateway_name)
        except ValueError:
            raise PaymentError(f"Gateway '{gateway_name}' not available.", gateway=gateway_name)

        metadata = {"order_id": order_id}
        intent = gateway.create_payment_intent(amount, currency, metadata)

        # Store payment record
        payment_id = str(uuid.uuid4())
        idempotency_key = str(uuid.uuid4())

        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                """
                INSERT INTO payments 
                    (id, order_id, gateway, gateway_payment_id, method, status,
                     amount, currency, idempotency_key, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE())
                """,
                (payment_id, order_id, gateway_name, intent.gateway_payment_id,
                 method, intent.status, amount, currency, idempotency_key),
            )
            txn.commit()

        audit_log("payment.created", resource_type="payment", resource_id=payment_id,
                  details={"order_id": order_id, "gateway": gateway_name, "amount": amount},
                  actor_id=actor_id)

        return {
            "payment_id": payment_id,
            "gateway": gateway_name,
            "gateway_payment_id": intent.gateway_payment_id,
            "client_secret": intent.client_secret,
            "status": intent.status,
            "amount": amount,
            "currency": currency,
        }

    def create_payment_link(self, order_id: str, amount: float, currency: str, gateway_name: str) -> str:
        """Generate a hosted payment link (for social commerce)."""
        gateway = GatewayRegistry.get(gateway_name)
        return gateway.create_payment_link(amount, currency, order_id)

    def process_refund(self, order_id: str, payment_id: str, amount: float, reason: str, actor_id: str) -> dict:
        """Process a refund through the original gateway."""
        from common.transaction import ReadOnlyConnection

        # Get payment record
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT gateway, gateway_payment_id, amount, currency FROM payments WHERE id = ? AND order_id = ?",
                (payment_id, order_id),
            )
            row = cursor.fetchone()

        if not row:
            from common.exceptions import NotFoundError
            raise NotFoundError("Payment", payment_id)

        gateway_name, gateway_payment_id, original_amount, currency = row

        if amount > original_amount:
            raise PaymentError("Refund amount exceeds original payment.", gateway=gateway_name)

        gateway = GatewayRegistry.get(gateway_name)
        result = gateway.refund_payment(gateway_payment_id, amount)

        if not result.success:
            raise PaymentError(f"Refund failed: {result.error}", gateway=gateway_name)

        # Store refund record
        refund_id = str(uuid.uuid4())
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                """
                INSERT INTO refunds 
                    (id, payment_id, order_id, amount, currency, reason, status,
                     gateway_refund_id, approved_by, processed_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'processed', ?, ?, GETUTCDATE(), GETUTCDATE())
                """,
                (refund_id, payment_id, order_id, amount, currency, reason,
                 result.gateway_refund_id, actor_id),
            )

            # Update order payment status
            cursor.execute(
                """
                UPDATE orders SET payment_status = 
                    CASE WHEN ? >= (SELECT total FROM orders WHERE id = ?) 
                         THEN 'refunded' ELSE 'partially_refunded' END,
                    updated_at = GETUTCDATE()
                WHERE id = ?
                """,
                (amount, order_id, order_id),
            )
            txn.commit()

        audit_log("refund.processed", resource_type="refund", resource_id=refund_id,
                  details={"order_id": order_id, "amount": amount, "reason": reason},
                  actor_id=actor_id)

        return {
            "refund_id": refund_id,
            "amount": amount,
            "currency": currency,
            "status": "processed",
            "gateway_refund_id": result.gateway_refund_id,
        }
