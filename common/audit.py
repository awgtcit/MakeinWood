"""
MakeinWood — Audit Logging
Append-only audit trail for all sensitive actions.
"""
import json
import uuid
import structlog
from datetime import datetime, timezone
from flask import request, g
from common.database import ConnectionPool

logger = structlog.get_logger(__name__)


class AuditLogger:
    """
    Append-only audit logger. All admin actions, order changes, payment events,
    and sensitive customer actions are recorded.
    """

    @staticmethod
    def log(
        action: str,
        resource_type: str = None,
        resource_id: str = None,
        details: dict = None,
        actor_id: str = None,
        actor_type: str = "user",
    ):
        """
        Log an auditable event.
        
        Args:
            action: Action identifier, e.g. 'order.created', 'product.updated'
            resource_type: Type of resource affected, e.g. 'order', 'product'
            resource_id: ID of the affected resource
            details: Additional context (will be PII-masked)
            actor_id: Who performed the action (defaults to current user)
            actor_type: 'user', 'system', 'agent', 'webhook'
        """
        try:
            # Get actor from Flask context if not provided
            if actor_id is None:
                actor_id = getattr(g, "current_user_id", None)

            # Get request context
            ip_address = None
            user_agent = None
            request_id = None
            if request:
                ip_address = request.remote_addr
                user_agent = request.headers.get("User-Agent", "")[:500]
                request_id = getattr(g, "request_id", None)

            # Mask PII in details
            masked_details = AuditLogger._mask_pii(details) if details else None

            pool = ConnectionPool.get_instance()
            conn = pool.get()
            try:
                conn.autocommit = True
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO audit_logs 
                        (timestamp, actor_id, actor_type, action, resource_type, 
                         resource_id, details, ip_address, user_agent, request_id)
                    VALUES 
                        (GETUTCDATE(), ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actor_id,
                        actor_type,
                        action,
                        resource_type,
                        str(resource_id) if resource_id else None,
                        json.dumps(masked_details) if masked_details else None,
                        ip_address,
                        user_agent,
                        str(request_id) if request_id else None,
                    ),
                )
                cursor.close()
            finally:
                pool.release(conn)

            logger.info(
                "audit_logged",
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                actor_type=actor_type,
            )

        except Exception as e:
            # Audit logging should never crash the main operation
            logger.error("audit_log_failed", action=action, error=str(e))

    @staticmethod
    def _mask_pii(details: dict) -> dict:
        """Mask PII fields in audit log details."""
        if not isinstance(details, dict):
            return details

        pii_fields = {"email", "phone", "address", "card_number", "ssn", "password"}
        masked = {}

        for key, value in details.items():
            if key.lower() in pii_fields:
                masked[key] = AuditLogger._mask_value(key, value)
            elif isinstance(value, dict):
                masked[key] = AuditLogger._mask_pii(value)
            else:
                masked[key] = value

        return masked

    @staticmethod
    def _mask_value(field: str, value) -> str:
        """Mask a specific PII value."""
        if value is None:
            return None
        value = str(value)
        if field == "email" and "@" in value:
            parts = value.split("@")
            return f"{parts[0][0]}***@***{parts[-1][-4:]}"
        elif field == "phone" and len(value) > 4:
            return f"***{value[-4:]}"
        elif field == "card_number" and len(value) > 4:
            return f"****{value[-4:]}"
        else:
            return "***MASKED***"


# Convenience alias
audit_log = AuditLogger.log
