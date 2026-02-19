"""
MakeinWood — Stripe Gateway Adapter
"""
import structlog
from flask import current_app
from payments.gateways.base import (
    PaymentGatewayBase, PaymentIntent, CaptureResult, RefundResult,
)

logger = structlog.get_logger(__name__)


class StripeGateway(PaymentGatewayBase):
    """Stripe payment gateway adapter."""

    def __init__(self):
        self._stripe = None

    @property
    def stripe(self):
        if self._stripe is None:
            import stripe
            stripe.api_key = current_app.config.get("STRIPE_SECRET_KEY", "")
            self._stripe = stripe
        return self._stripe

    def create_payment_intent(self, amount: float, currency: str, metadata: dict = None) -> PaymentIntent:
        """Create a Stripe PaymentIntent."""
        try:
            intent = self.stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Stripe uses cents
                currency=currency.lower(),
                metadata=metadata or {},
                automatic_payment_methods={"enabled": True},
            )
            return PaymentIntent(
                gateway="stripe",
                gateway_payment_id=intent.id,
                client_secret=intent.client_secret,
                amount=amount,
                currency=currency,
                status=intent.status,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("stripe_payment_intent_failed", error=str(e))
            raise

    def capture_payment(self, payment_intent_id: str) -> CaptureResult:
        """Capture a Stripe PaymentIntent."""
        try:
            intent = self.stripe.PaymentIntent.capture(payment_intent_id)
            charges = intent.charges.data[0] if intent.charges.data else None
            return CaptureResult(
                success=True,
                gateway_payment_id=intent.id,
                amount=intent.amount / 100,
                fee=charges.balance_transaction.fee / 100 if charges and hasattr(charges, "balance_transaction") else None,
                net_amount=charges.balance_transaction.net / 100 if charges and hasattr(charges, "balance_transaction") else None,
                error=None,
            )
        except Exception as e:
            logger.error("stripe_capture_failed", error=str(e))
            return CaptureResult(success=False, gateway_payment_id=payment_intent_id,
                               amount=0, fee=None, net_amount=None, error=str(e))

    def refund_payment(self, payment_id: str, amount: float) -> RefundResult:
        """Issue a Stripe refund."""
        try:
            refund = self.stripe.Refund.create(
                payment_intent=payment_id,
                amount=int(amount * 100),
            )
            return RefundResult(
                success=True,
                gateway_refund_id=refund.id,
                amount=refund.amount / 100,
                error=None,
            )
        except Exception as e:
            logger.error("stripe_refund_failed", error=str(e))
            return RefundResult(success=False, gateway_refund_id="", amount=amount, error=str(e))

    def create_payment_link(self, amount: float, currency: str, order_id: str, expiry_minutes: int = 30) -> str:
        """Generate a Stripe Checkout session link."""
        try:
            session = self.stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{
                    "price_data": {
                        "currency": currency.lower(),
                        "product_data": {"name": f"Order {order_id}"},
                        "unit_amount": int(amount * 100),
                    },
                    "quantity": 1,
                }],
                mode="payment",
                success_url=f"{current_app.config['APP_URL']}/order/success?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{current_app.config['APP_URL']}/order/cancel",
                metadata={"order_id": order_id},
                expires_at=None,  # Stripe auto-expires after 24h
            )
            return session.url
        except Exception as e:
            logger.error("stripe_payment_link_failed", error=str(e))
            raise

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify Stripe webhook signature."""
        try:
            webhook_secret = current_app.config.get("STRIPE_WEBHOOK_SECRET", "")
            self.stripe.Webhook.construct_event(payload, signature, webhook_secret)
            return True
        except Exception:
            return False

    def get_payment_status(self, payment_id: str) -> str:
        """Get Stripe payment status."""
        try:
            intent = self.stripe.PaymentIntent.retrieve(payment_id)
            return intent.status
        except Exception as e:
            logger.error("stripe_status_check_failed", error=str(e))
            return "unknown"
