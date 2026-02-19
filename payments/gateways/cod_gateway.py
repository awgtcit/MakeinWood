"""
MakeinWood — COD (Cash On Delivery) Gateway
Internal pseudo-gateway for COD orders.
"""
import uuid
import structlog
from payments.gateways.base import (
    PaymentGatewayBase, PaymentIntent, CaptureResult, RefundResult,
)

logger = structlog.get_logger(__name__)


class CODGateway(PaymentGatewayBase):
    """
    Pseudo-gateway for Cash On Delivery orders.
    No real payment processing — just state management.
    """

    def create_payment_intent(self, amount: float, currency: str, metadata: dict = None) -> PaymentIntent:
        """Create a COD payment record (no real charge)."""
        return PaymentIntent(
            gateway="cod",
            gateway_payment_id=f"cod_{uuid.uuid4().hex[:16]}",
            client_secret=None,
            amount=amount,
            currency=currency,
            status="cod_pending",
            metadata=metadata or {},
        )

    def capture_payment(self, payment_intent_id: str) -> CaptureResult:
        """Mark COD as collected (called when delivery agent confirms collection)."""
        return CaptureResult(
            success=True,
            gateway_payment_id=payment_intent_id,
            amount=0,  # Amount set from order
            fee=0,
            net_amount=0,
            error=None,
        )

    def refund_payment(self, payment_id: str, amount: float) -> RefundResult:
        """COD refund (manual process)."""
        return RefundResult(
            success=True,
            gateway_refund_id=f"cod_refund_{uuid.uuid4().hex[:8]}",
            amount=amount,
            error=None,
        )

    def create_payment_link(self, amount: float, currency: str, order_id: str, expiry_minutes: int = 30) -> str:
        """COD doesn't use payment links."""
        return ""

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """COD doesn't have webhooks."""
        return True

    def get_payment_status(self, payment_id: str) -> str:
        return "cod_pending"
