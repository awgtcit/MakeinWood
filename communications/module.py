"""
MakeinWood — Communications Module
Email, SMS, push notifications, and notification preferences.
"""
import uuid
import json
import structlog
from flask import Blueprint, request, g, current_app
from common.transaction import TransactionManager, ReadOnlyConnection
from common.responses import success_response
from common.audit import audit_log
from auth.decorators import require_auth, require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Email Service
# ──────────────────────────────────────────────

class EmailService:
    """Send transactional emails via SMTP or third-party provider."""

    def send(self, to_email: str, subject: str, template: str,
             context: dict = None, sender: str = None):
        """
        Send a templated email.
        In production, integrate with SendGrid / AWS SES / SMTP.
        """
        notification_id = str(uuid.uuid4())
        context = context or {}

        # Persist notification record
        self._store_notification(notification_id, to_email, "email", subject,
                                 template, context)

        # TODO: Actual email sending via SMTP/SendGrid
        logger.info("email_sent", to=to_email, subject=subject, template=template)
        return notification_id

    def send_order_confirmation(self, order):
        return self.send(
            to_email=order["customer_email"],
            subject=f"Order Confirmed — {order['order_number']}",
            template="order_confirmation",
            context={"order": order},
        )

    def send_shipping_update(self, order):
        return self.send(
            to_email=order["customer_email"],
            subject=f"Your order {order['order_number']} has shipped!",
            template="shipping_update",
            context={"order": order},
        )

    def send_booking_confirmation(self, booking):
        return self.send(
            to_email=booking["customer_email"],
            subject=f"Booking Confirmed — {booking['service_name']}",
            template="booking_confirmation",
            context={"booking": booking},
        )

    def _store_notification(self, notif_id, recipient, channel, subject,
                             template, context):
        try:
            with TransactionManager() as txn:
                cursor = txn.cursor()
                cursor.execute(
                    """
                    INSERT INTO notifications (id, recipient, channel, subject,
                                               template, context_json, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'sent', GETUTCDATE())
                    """,
                    (notif_id, recipient, channel, subject, template,
                     json.dumps(context, default=str)),
                )
                txn.commit()
        except Exception as e:
            logger.error("notification_store_failed", error=str(e))


# ──────────────────────────────────────────────
# SMS Service
# ──────────────────────────────────────────────

class SMSService:
    """Send SMS via Twilio or similar provider."""

    def send(self, to_phone: str, message: str):
        notification_id = str(uuid.uuid4())
        # TODO: Twilio integration
        logger.info("sms_sent", to=to_phone, length=len(message))
        return notification_id

    def send_otp(self, to_phone: str, otp: str):
        return self.send(to_phone, f"Your MakeinWood verification code is: {otp}. Valid for 10 minutes.")


# ──────────────────────────────────────────────
# Notification Center
# ──────────────────────────────────────────────

class NotificationService:
    """
    Unified notification dispatch — routes to email, SMS, push, or in-app
    based on user preferences and notification type.
    """

    def __init__(self):
        self.email = EmailService()
        self.sms = SMSService()

    def notify(self, user_id: str, event_type: str, data: dict):
        """
        Send a notification based on the event type and user preferences.
        """
        prefs = self._get_preferences(user_id)

        # Always send in-app notification
        self._create_in_app(user_id, event_type, data)

        # Check preferences for other channels
        if prefs.get("email", True) and data.get("email"):
            self.email.send(data["email"], data.get("subject", event_type),
                           event_type, data)

        if prefs.get("sms", False) and data.get("phone"):
            self.sms.send(data["phone"], data.get("sms_message", ""))

    def get_user_notifications(self, user_id, page=1, per_page=20):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, event_type, title, message, is_read, created_at
                FROM in_app_notifications
                WHERE user_id = ?
                ORDER BY created_at DESC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """,
                (user_id, (page - 1) * per_page, per_page),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def mark_read(self, notification_id, user_id):
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                "UPDATE in_app_notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
                (notification_id, user_id),
            )
            txn.commit()

    def _create_in_app(self, user_id, event_type, data):
        try:
            with TransactionManager() as txn:
                cursor = txn.cursor()
                notif_id = str(uuid.uuid4())
                cursor.execute(
                    """
                    INSERT INTO in_app_notifications (id, user_id, event_type, title,
                                                       message, is_read, created_at)
                    VALUES (?, ?, ?, ?, ?, 0, GETUTCDATE())
                    """,
                    (notif_id, user_id, event_type,
                     data.get("title", event_type),
                     data.get("message", "")),
                )
                txn.commit()
        except Exception as e:
            logger.error("in_app_notification_failed", error=str(e))

    def _get_preferences(self, user_id):
        try:
            with ReadOnlyConnection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT preferences_json FROM notification_preferences WHERE user_id = ?",
                    (user_id,),
                )
                row = cursor.fetchone()
                return json.loads(row[0]) if row else {"email": True, "sms": False, "push": False}
        except Exception:
            return {"email": True, "sms": False, "push": False}


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/v1/notifications")
notification_service = NotificationService()


@notifications_bp.route("", methods=["GET"])
@require_auth
def list_my_notifications():
    """Get current user's notifications."""
    page = request.args.get("page", 1, type=int)
    items = notification_service.get_user_notifications(g.current_user_id, page)
    return success_response(data=items)


@notifications_bp.route("/<notification_id>/read", methods=["POST"])
@require_auth
def mark_notification_read(notification_id):
    """Mark a notification as read."""
    notification_service.mark_read(notification_id, g.current_user_id)
    return success_response(message="Marked as read.")
