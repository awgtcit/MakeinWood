"""
MakeinWood — Social Commerce Agent State Machine
Full conversation lifecycle from greeting through payment to completion.
States aligned with the SPEC social-agent flow.
"""
import structlog
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional

logger = structlog.get_logger(__name__)


class ConversationState(str, Enum):
    GREETING = "GREETING"
    BROWSING = "BROWSING"
    PRODUCT_DETAIL = "PRODUCT_DETAIL"
    VARIANT_SELECTION = "VARIANT_SELECTION"
    CART = "CART"
    ADDRESS_COLLECTION = "ADDRESS_COLLECTION"
    CHECKOUT = "CHECKOUT"
    PAYMENT_METHOD = "PAYMENT_METHOD"
    PAYMENT = "PAYMENT"
    COMPLETED = "COMPLETED"
    SUPPORT = "SUPPORT"
    ESCALATED = "ESCALATED"


# Valid state transitions
TRANSITIONS = {
    ConversationState.GREETING: [
        ConversationState.BROWSING,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.BROWSING: [
        ConversationState.PRODUCT_DETAIL,
        ConversationState.CART,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.PRODUCT_DETAIL: [
        ConversationState.VARIANT_SELECTION,
        ConversationState.BROWSING,
        ConversationState.CART,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.VARIANT_SELECTION: [
        ConversationState.CART,
        ConversationState.PRODUCT_DETAIL,
        ConversationState.BROWSING,
        ConversationState.ESCALATED,
    ],
    ConversationState.CART: [
        ConversationState.BROWSING,
        ConversationState.ADDRESS_COLLECTION,
        ConversationState.CHECKOUT,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.ADDRESS_COLLECTION: [
        ConversationState.CHECKOUT,
        ConversationState.PAYMENT_METHOD,
        ConversationState.CART,
        ConversationState.ESCALATED,
    ],
    ConversationState.CHECKOUT: [
        ConversationState.CART,
        ConversationState.PAYMENT_METHOD,
        ConversationState.PAYMENT,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.PAYMENT_METHOD: [
        ConversationState.PAYMENT,
        ConversationState.CHECKOUT,
        ConversationState.ESCALATED,
    ],
    ConversationState.PAYMENT: [
        ConversationState.COMPLETED,
        ConversationState.CHECKOUT,
        ConversationState.SUPPORT,
        ConversationState.ESCALATED,
    ],
    ConversationState.COMPLETED: [
        ConversationState.BROWSING,
        ConversationState.SUPPORT,
    ],
    ConversationState.SUPPORT: [
        ConversationState.BROWSING,
        ConversationState.ESCALATED,
    ],
    ConversationState.ESCALATED: [],  # terminal state; human takes over
}


@dataclass
class ConversationContext:
    """In-memory context for a conversation session."""
    session_id: str
    customer_id: Optional[str] = None
    channel: str = "whatsapp"
    state: ConversationState = ConversationState.GREETING
    language: str = "en"
    country_code: str = "IN"
    currency: str = "INR"
    cart_items: list = field(default_factory=list)
    current_product_id: Optional[str] = None
    order_id: Optional[str] = None
    escalation_reason: Optional[str] = None
    message_count: int = 0
    abuse_strikes: int = 0
    sentiment_score: float = 0.0
    metadata: dict = field(default_factory=dict)


class StateMachine:
    """Manages conversation state transitions with validation."""

    def transition(self, ctx: ConversationContext, new_state: ConversationState,
                   reason: str = "") -> bool:
        """
        Attempt to transition to a new state.
        Returns True if transition is valid and performed.
        """
        if new_state not in TRANSITIONS.get(ctx.state, []):
            logger.warning(
                "invalid_transition",
                session=ctx.session_id,
                from_state=ctx.state.value,
                to_state=new_state.value,
            )
            return False

        old_state = ctx.state
        ctx.state = new_state

        logger.info(
            "state_transition",
            session=ctx.session_id,
            from_state=old_state.value,
            to_state=new_state.value,
            reason=reason,
        )
        return True

    def can_transition(self, ctx: ConversationContext, new_state: ConversationState) -> bool:
        """Check if a transition is valid without performing it."""
        return new_state in TRANSITIONS.get(ctx.state, [])

    def force_escalate(self, ctx: ConversationContext, reason: str):
        """Force escalation regardless of current state (safety measure)."""
        ctx.state = ConversationState.ESCALATED
        ctx.escalation_reason = reason
        logger.warning(
            "forced_escalation",
            session=ctx.session_id,
            reason=reason,
        )
