"""
MakeinWood — Razorpay Gateway Adapter
"""
import hashlib
import hmac
import structlog
from flask import current_app
from payments.gateways.base import (
    PaymentGatewayBase, PaymentIntent, CaptureResult, RefundResult,
)

logger = structlog.get_logger(__name__)


class RazorpayGateway(PaymentGatewayBase):
    """Razorpay payment gateway adapter (India, SEA markets)."""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        if self._client is None:
            import razorpay
            self._client = razorpay.Client(
                auth=(
                    current_app.config.get("RAZORPAY_KEY_ID", ""),
                    current_app.config.get("RAZORPAY_KEY_SECRET", ""),
                )
            )
        return self._client

    def create_payment_intent(self, amount: float, currency: str, metadata: dict = None) -> PaymentIntent:
        """Create a Razorpay Order."""
        try:
            order = self.client.order.create({
                "amount": int(amount * 100),  # Razorpay uses paise
                "currency": currency.upper(),
                "notes": metadata or {},
            })
            return PaymentIntent(
                gateway="razorpay",
                gateway_payment_id=order["id"],
                client_secret=order["id"],  # Razorpay uses order_id as client reference
                amount=amount,
                currency=currency,
                status=order["status"],
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("razorpay_order_create_failed", error=str(e))
            raise

    def capture_payment(self, payment_intent_id: str) -> CaptureResult:
        """Capture a Razorpay payment."""
        try:
            payment = self.client.payment.fetch(payment_intent_id)
            if payment["status"] == "captured":
                return CaptureResult(
                    success=True, gateway_payment_id=payment["id"],
                    amount=payment["amount"] / 100, fee=payment.get("fee", 0) / 100,
                    net_amount=(payment["amount"] - payment.get("fee", 0)) / 100,
                    error=None,
                )
            # Try to capture
            result = self.client.payment.capture(payment_intent_id, payment["amount"])
            return CaptureResult(
                success=True, gateway_payment_id=result["id"],
                amount=result["amount"] / 100, fee=result.get("fee", 0) / 100,
                net_amount=(result["amount"] - result.get("fee", 0)) / 100,
                error=None,
            )
        except Exception as e:
            logger.error("razorpay_capture_failed", error=str(e))
            return CaptureResult(success=False, gateway_payment_id=payment_intent_id,
                               amount=0, fee=None, net_amount=None, error=str(e))

    def refund_payment(self, payment_id: str, amount: float) -> RefundResult:
        """Issue a Razorpay refund."""
        try:
            refund = self.client.payment.refund(payment_id, int(amount * 100))
            return RefundResult(
                success=True, gateway_refund_id=refund["id"],
                amount=refund["amount"] / 100, error=None,
            )
        except Exception as e:
            logger.error("razorpay_refund_failed", error=str(e))
            return RefundResult(success=False, gateway_refund_id="", amount=amount, error=str(e))

    def create_payment_link(self, amount: float, currency: str, order_id: str, expiry_minutes: int = 30) -> str:
        """Create a Razorpay Payment Link."""
        try:
            import time
            link = self.client.payment_link.create({
                "amount": int(amount * 100),
                "currency": currency.upper(),
                "description": f"Payment for Order {order_id}",
                "expire_by": int(time.time()) + (expiry_minutes * 60),
                "notes": {"order_id": order_id},
                "callback_url": f"{current_app.config['APP_URL']}/order/success",
            })
            return link["short_url"]
        except Exception as e:
            logger.error("razorpay_payment_link_failed", error=str(e))
            raise

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify Razorpay webhook signature."""
        try:
            secret = current_app.config.get("RAZORPAY_WEBHOOK_SECRET", "")
            expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature)
        except Exception:
            return False

    def get_payment_status(self, payment_id: str) -> str:
        """Get Razorpay payment status."""
        try:
            payment = self.client.payment.fetch(payment_id)
            return payment["status"]
        except Exception as e:
            logger.error("razorpay_status_check_failed", error=str(e))
            return "unknown"
