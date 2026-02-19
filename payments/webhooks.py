"""
MakeinWood — Payment Webhook Handlers
Processes incoming payment event webhooks from all gateways.
"""
import json
import structlog
from flask import Blueprint, request
from common.transaction import TransactionManager
from common.audit import audit_log
from common.responses import success_response, error_response

logger = structlog.get_logger(__name__)

webhooks_bp = Blueprint("webhooks", __name__, url_prefix="/api/v1/webhooks")


@webhooks_bp.route("/payment/stripe", methods=["POST"])
def stripe_webhook():
    """Handle Stripe webhook events."""
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "")

    from payments.gateways.base import GatewayRegistry
    try:
        gateway = GatewayRegistry.get("stripe")
    except ValueError:
        return error_response("Stripe gateway not configured", status_code=503)

    if not gateway.verify_webhook_signature(payload, sig_header):
        logger.warning("stripe_webhook_signature_invalid")
        return error_response("Invalid signature", status_code=400)

    event = json.loads(payload)
    event_type = event.get("type", "")
    event_id = event.get("id", "")

    # Idempotency: check if already processed
    if _is_event_processed(event_id):
        return success_response(message="Already processed")

    logger.info("stripe_webhook_received", event_type=event_type, event_id=event_id)

    try:
        if event_type == "payment_intent.succeeded":
            _handle_payment_succeeded(event["data"]["object"], "stripe")
        elif event_type == "payment_intent.payment_failed":
            _handle_payment_failed(event["data"]["object"], "stripe")
        elif event_type == "charge.refunded":
            _handle_refund_processed(event["data"]["object"], "stripe")
        elif event_type == "charge.dispute.created":
            _handle_dispute_created(event["data"]["object"], "stripe")

        _mark_event_processed(event_id)
    except Exception as e:
        logger.error("stripe_webhook_processing_failed", error=str(e), event_type=event_type)
        return error_response("Processing failed", status_code=500)

    return success_response(message="Processed")


@webhooks_bp.route("/payment/razorpay", methods=["POST"])
def razorpay_webhook():
    """Handle Razorpay webhook events."""
    payload = request.get_data()
    sig_header = request.headers.get("X-Razorpay-Signature", "")

    from payments.gateways.base import GatewayRegistry
    try:
        gateway = GatewayRegistry.get("razorpay")
    except ValueError:
        return error_response("Razorpay gateway not configured", status_code=503)

    if not gateway.verify_webhook_signature(payload, sig_header):
        logger.warning("razorpay_webhook_signature_invalid")
        return error_response("Invalid signature", status_code=400)

    event = json.loads(payload)
    event_type = event.get("event", "")
    event_id = event.get("account_id", "") + "_" + str(event.get("created_at", ""))

    if _is_event_processed(event_id):
        return success_response(message="Already processed")

    logger.info("razorpay_webhook_received", event_type=event_type)

    try:
        obj = event.get("payload", {}).get("payment", {}).get("entity", {})
        if event_type == "payment.captured":
            _handle_payment_succeeded(obj, "razorpay")
        elif event_type == "payment.failed":
            _handle_payment_failed(obj, "razorpay")
        elif event_type == "refund.processed":
            refund_obj = event.get("payload", {}).get("refund", {}).get("entity", {})
            _handle_refund_processed(refund_obj, "razorpay")

        _mark_event_processed(event_id)
    except Exception as e:
        logger.error("razorpay_webhook_processing_failed", error=str(e))
        return error_response("Processing failed", status_code=500)

    return success_response(message="Processed")


def _handle_payment_succeeded(payment_obj: dict, gateway: str):
    """Process successful payment: update order status, send confirmation."""
    from orders.repository import OrderRepository
    order_repo = OrderRepository()

    gateway_id = payment_obj.get("id", "")
    order_id = payment_obj.get("metadata", {}).get("order_id") or payment_obj.get("notes", {}).get("order_id")

    if not order_id:
        logger.warning("payment_succeeded_no_order_id", gateway=gateway, gateway_id=gateway_id)
        return

    with TransactionManager() as txn:
        cursor = txn.cursor()
        # Update payment record
        cursor.execute(
            """
            UPDATE payments SET status = 'captured', captured_at = GETUTCDATE()
            WHERE gateway = ? AND gateway_payment_id = ?
            """,
            (gateway, gateway_id),
        )
        # Update order
        order_repo.update_payment_status(order_id, "paid", txn)
        order_repo.update_status(order_id, "confirmed", txn)
        txn.commit()

    audit_log("payment.succeeded", resource_type="payment",
              details={"gateway": gateway, "gateway_id": gateway_id, "order_id": order_id},
              actor_type="webhook")

    logger.info("payment_succeeded", order_id=order_id, gateway=gateway)

    # TODO: Send confirmation email/notification


def _handle_payment_failed(payment_obj: dict, gateway: str):
    """Process failed payment."""
    gateway_id = payment_obj.get("id", "")
    error_code = payment_obj.get("error_code") or payment_obj.get("error", {}).get("code", "")
    error_msg = payment_obj.get("error_message") or payment_obj.get("error", {}).get("description", "")

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            """
            UPDATE payments SET status = 'failed', error_code = ?, error_message = ?
            WHERE gateway = ? AND gateway_payment_id = ?
            """,
            (error_code, error_msg, gateway, gateway_id),
        )
        txn.commit()

    audit_log("payment.failed", resource_type="payment",
              details={"gateway": gateway, "gateway_id": gateway_id, "error": error_code},
              actor_type="webhook")

    logger.warning("payment_failed", gateway_id=gateway_id, error=error_code)


def _handle_refund_processed(refund_obj: dict, gateway: str):
    """Process completed refund."""
    audit_log("refund.processed", resource_type="refund",
              details={"gateway": gateway, "refund_id": refund_obj.get("id")},
              actor_type="webhook")
    logger.info("refund_processed", gateway=gateway)


def _handle_dispute_created(dispute_obj: dict, gateway: str):
    """Handle payment dispute (chargeback)."""
    audit_log("payment.disputed", resource_type="payment",
              details={"gateway": gateway, "dispute_id": dispute_obj.get("id")},
              actor_type="webhook")
    logger.warning("payment_disputed", gateway=gateway)
    # TODO: Create support ticket, notify admin


def _is_event_processed(event_id: str) -> bool:
    """Check if webhook event was already processed (idempotency)."""
    # In production, use Redis for fast dedup
    from common.transaction import ReadOnlyConnection
    try:
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM webhook_events WHERE event_id = ?", (event_id,)
            )
            return cursor.fetchone() is not None
    except Exception:
        return False


def _mark_event_processed(event_id: str):
    """Mark webhook event as processed."""
    from common.transaction import TransactionManager
    try:
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                "INSERT INTO webhook_events (event_id, processed_at) VALUES (?, GETUTCDATE())",
                (event_id,),
            )
            txn.commit()
    except Exception as e:
        logger.error("mark_event_failed", event_id=event_id, error=str(e))
