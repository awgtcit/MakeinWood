"""
MakeinWood — Social Commerce Agent Controllers
Webhook endpoints for WhatsApp / Instagram / web chat integrations.
"""
import hmac
import hashlib
from flask import Blueprint, request, g, current_app
from social_agent.services import SocialAgentService
from auth.decorators import require_permissions, require_auth
from common.responses import success_response
from common.exceptions import ValidationError, AuthenticationError

social_bp = Blueprint("social", __name__, url_prefix="/api/v1/social")
agent_service = SocialAgentService()


# ──────────────────────────────────────────────
# WhatsApp Webhook (Meta Cloud API)
# ──────────────────────────────────────────────

@social_bp.route("/whatsapp/webhook", methods=["GET"])
def whatsapp_verify():
    """WhatsApp webhook verification (hub.challenge)."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    verify_token = current_app.config.get("WHATSAPP_VERIFY_TOKEN")
    if mode == "subscribe" and token == verify_token:
        return challenge, 200
    return "Forbidden", 403


@social_bp.route("/whatsapp/webhook", methods=["POST"])
def whatsapp_incoming():
    """Receive WhatsApp messages and respond via the AI agent."""
    payload = request.get_json(silent=True)
    if not payload:
        return "", 200

    # Parse Meta webhook format
    try:
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return "", 200  # status update, not a message

        msg = messages[0]
        sender = msg.get("from", "")
        text = msg.get("text", {}).get("body", "")

        if not text:
            return "", 200  # media message, skip for now

        # Use phone number as session ID
        session_id = f"wa_{sender}"
        result = agent_service.handle_message(
            session_id=session_id,
            message=text,
            channel="whatsapp",
        )

        # Send reply back via WhatsApp API
        _send_whatsapp_reply(sender, result["reply"])

    except Exception as e:
        import structlog
        structlog.get_logger().error("whatsapp_webhook_error", error=str(e))

    return "", 200


@social_bp.route("/webchat/message", methods=["POST"])
def webchat_message():
    """Web chat endpoint for the storefront chat widget."""
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    session_id = data.get("session_id")

    if not message:
        raise ValidationError("Message is required.")
    if not session_id:
        import uuid
        session_id = f"web_{uuid.uuid4().hex[:12]}"

    customer_id = data.get("customer_id")

    result = agent_service.handle_message(
        session_id=session_id,
        message=message,
        channel="web",
        customer_id=customer_id,
    )
    return success_response(data=result)


# ──────────────────────────────────────────────
# Admin endpoints
# ──────────────────────────────────────────────

@social_bp.route("/sessions/<session_id>", methods=["GET"])
@require_permissions("orders.view")
def get_session(session_id):
    """Admin: inspect a conversation session."""
    session = agent_service.get_session(session_id)
    if not session:
        from common.exceptions import NotFoundError
        raise NotFoundError("Session")
    return success_response(data=session)


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _send_whatsapp_reply(to_phone: str, text: str):
    """Send a text reply via Meta WhatsApp Cloud API."""
    import requests
    token = current_app.config.get("WHATSAPP_ACCESS_TOKEN")
    phone_id = current_app.config.get("WHATSAPP_PHONE_NUMBER_ID")

    if not token or not phone_id:
        import structlog
        structlog.get_logger().warning("whatsapp_not_configured")
        return

    url = f"https://graph.facebook.com/v18.0/{phone_id}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": text},
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        import structlog
        structlog.get_logger().error("whatsapp_send_failed", error=str(e))
