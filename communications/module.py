"""
MakeinWood — Communications Module
Email, SMS, push notifications, and notification preferences.
"""
import re
import uuid
import json
import smtplib
from email.mime.text import MIMEText

import structlog
from flask import Blueprint, request, g, current_app
from common.transaction import TransactionManager, ReadOnlyConnection
from common.responses import success_response, error_response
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
        """Send a plain-text email via SMTP (body comes from context['body'])."""
        # ponytail: no DB persistence here — notifications.user_id FK requires a real
        # user, which EmailService never has; structured logs are the send audit trail.
        notification_id = str(uuid.uuid4())
        context = context or {}

        # Deliver via SMTP; a failed send never breaks the calling flow.
        try:
            self._deliver_smtp(to_email, subject,
                               context.get("body") or subject, sender)
            logger.info("email_sent", to=to_email, subject=subject, template=template)
        except Exception as e:
            logger.error("email_send_failed", to=to_email, subject=subject, error=str(e))
        return notification_id

    def _deliver_smtp(self, to_email: str, subject: str, body: str, sender: str = None):
        cfg = current_app.config
        if not cfg.get("SMTP_USER") or not cfg.get("SMTP_PASSWORD"):
            logger.warning("smtp_not_configured_email_skipped", to=to_email)
            return
        # M365 rejects sending as an address the account doesn't own (SendAsDenied),
        # so From must be the authenticated mailbox; branding goes in the display
        # name and replies are steered to the store address via Reply-To.
        smtp_user = cfg["SMTP_USER"]
        from_addr = smtp_user if "@" in smtp_user else (sender or cfg["SMTP_FROM_EMAIL"])
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = f'{cfg.get("SMTP_FROM_NAME", "MakeinWood")} <{from_addr}>'
        msg["Reply-To"] = sender or cfg["SMTP_FROM_EMAIL"]
        msg["To"] = to_email
        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=15) as server:
            server.starttls()
            server.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            server.send_message(msg)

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


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@notifications_bp.route("/subscribe", methods=["POST"])
def subscribe_newsletter():
    """Public newsletter signup: store the email, welcome the subscriber,
    and notify the store admin. Duplicate signups are silently accepted."""
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not email or len(email) > 255 or not _EMAIL_RE.match(email):
        return error_response(message="Please provide a valid email address.", status_code=400)

    is_new = False
    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute("SELECT 1 FROM newsletter_subscribers WHERE email = ?", (email,))
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO newsletter_subscribers (id, email) VALUES (?, ?)",
                (str(uuid.uuid4()), email),
            )
            is_new = True
        txn.commit()

    if is_new:  # only mail on first signup — resubmits can't be used to spam an inbox
        notification_service.email.send(
            to_email=email,
            subject="Welcome to MakeinWood 🌿",
            template="newsletter_welcome",
            context={"body": (
                "Thank you for subscribing to MakeinWood!\n\n"
                "You'll be the first to hear about limited collection drops, "
                "styling notes and workshop updates.\n\n"
                "Browse the collection: https://makeinwood.online/shop\n\n"
                "— The MakeinWood Team"
            )},
        )
        admin_email = current_app.config.get("ADMIN_EMAIL")
        if admin_email:
            notification_service.email.send(
                to_email=admin_email,
                subject=f"New newsletter subscriber: {email}",
                template="newsletter_admin_notice",
                context={"body": f"New newsletter signup on makeinwood.online:\n\n{email}"},
            )

    return success_response(message="Subscribed successfully.")


@notifications_bp.route("/contact", methods=["POST"])
def contact_message():
    """Public contact form: store the enquiry and email it to the store admin."""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()[:120]
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()[:40]
    subject = (data.get("subject") or "general").strip()[:40]
    message = (data.get("message") or "").strip()

    if not name or not message or not _EMAIL_RE.match(email) or len(email) > 255:
        return error_response(message="Please provide your name, a valid email, and a message.", status_code=400)
    if len(message) > 5000:
        return error_response(message="Message is too long (max 5000 characters).", status_code=400)

    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            """
            INSERT INTO contact_messages (id, name, email, phone, subject, message)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), name, email, phone or None, subject, message),
        )
        txn.commit()

    admin_email = current_app.config.get("ADMIN_EMAIL")
    if admin_email:
        notification_service.email.send(
            to_email=admin_email,
            subject=f"Contact form [{subject}] — {name}",
            template="contact_form",
            context={"body": (
                f"New enquiry via makeinwood.online/contact:\n\n"
                f"Name: {name}\nEmail: {email}\nPhone: {phone or '-'}\n"
                f"Subject: {subject}\n\n{message}"
            )},
            sender=email,  # Reply-To → the customer, so you can reply directly
        )

    return success_response(message="Message received. We will get back to you within 24 hours.")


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
