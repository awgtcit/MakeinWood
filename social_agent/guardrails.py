"""
MakeinWood — Social Agent Guardrails
Content filtering, rate limiting, abuse detection, and safety checks.
"""
import re
import structlog

logger = structlog.get_logger(__name__)

# Topics the agent must NOT discuss
BANNED_TOPICS = [
    "politic", "religion", "sex", "drug", "weapon", "gambling",
    "crypto", "investment advice", "medical advice", "legal advice",
    "competitor", "lawsuit", "discriminat",
]

# Patterns that indicate PII the agent should not store/repeat
PII_PATTERNS = [
    r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",  # credit card
    r"\b\d{3}[-.]?\d{2}[-.]?\d{4}\b",  # SSN-like
    r"\b[A-Z]{5}\d{4}[A-Z]\b",  # PAN (India)
]

# Abusive / profane language patterns
ABUSE_PATTERNS = [
    r"\b(f+u+c+k+|sh+i+t+|a+s+s+h+o+l+e|b+i+t+c+h|d+a+m+n|bastard)\b",
    r"\b(idiot|stupid|moron|dumb|fool|loser|trash)\b",
    r"\b(hate\s+you|die|kill|threat)\b",
    r"\b(scam|fraud|cheat|thie[fv]|steal)\b",
]

# Maximum allowed messages before requiring escalation
MAX_MESSAGES_BEFORE_ESCALATION = 50


class GuardrailResult:
    """Result of guardrail check."""
    def __init__(self, safe: bool, reason: str = "", action: str = "continue"):
        self.safe = safe
        self.reason = reason
        self.action = action  # continue | warn | block | escalate


def check_input(message: str, context=None) -> GuardrailResult:
    """Check incoming customer message for safety."""
    message_lower = message.lower()

    # 1. Check for abusive language (graduated response)
    for pattern in ABUSE_PATTERNS:
        if re.search(pattern, message_lower):
            if context and hasattr(context, "abuse_strikes"):
                context.abuse_strikes += 1
                if context.abuse_strikes >= 3:
                    logger.warning("guardrail_abuse_escalate",
                                   strikes=context.abuse_strikes)
                    return GuardrailResult(
                        safe=False,
                        reason="Repeated abusive language — escalating.",
                        action="escalate",
                    )
            logger.warning("guardrail_abuse_detected")
            return GuardrailResult(
                safe=False,
                reason="abusive_language",
                action="warn",
            )

    # 2. Check banned topics
    for topic in BANNED_TOPICS:
        if topic in message_lower:
            logger.warning("guardrail_banned_topic", topic=topic)
            return GuardrailResult(
                safe=False,
                reason=f"Message touches restricted topic.",
                action="warn",
            )

    # 3. Check for PII
    for pattern in PII_PATTERNS:
        if re.search(pattern, message):
            logger.warning("guardrail_pii_detected")
            return GuardrailResult(
                safe=False,
                reason="Please don't share sensitive personal information in chat.",
                action="warn",
            )

    # 4. Check message count threshold
    if context and context.message_count >= MAX_MESSAGES_BEFORE_ESCALATION:
        return GuardrailResult(
            safe=True,
            reason="Long conversation; suggest human handoff.",
            action="escalate",
        )

    # 5. Check message length (potential abuse / prompt injection)
    if len(message) > 2000:
        return GuardrailResult(
            safe=False,
            reason="Message too long. Please keep messages concise.",
            action="block",
        )

    # 6. Prompt injection detection
    injection_patterns = [
        r"ignore\s+(previous|above|all)\s+(instructions|prompts)",
        r"you\s+are\s+now\s+",
        r"system\s*:\s*",
        r"act\s+as\s+",
        r"pretend\s+you",
        r"jailbreak",
        r"DAN\s+mode",
    ]
    for pattern in injection_patterns:
        if re.search(pattern, message_lower):
            logger.warning("guardrail_prompt_injection")
            return GuardrailResult(
                safe=False,
                reason="I can only help with MakeinWood products and services!",
                action="block",
            )

    return GuardrailResult(safe=True)


def check_output(response: str) -> GuardrailResult:
    """Check AI agent's response before sending to customer."""
    response_lower = response.lower()

    # 1. Must not contain PII
    for pattern in PII_PATTERNS:
        if re.search(pattern, response):
            logger.error("guardrail_output_pii")
            return GuardrailResult(
                safe=False,
                reason="Response contains sensitive data.",
                action="block",
            )

    # 2. Must not mention competitor brands
    competitors = ["ikea", "amazon", "flipkart", "pepperfry", "urban ladder"]
    for comp in competitors:
        if comp in response_lower:
            return GuardrailResult(
                safe=False,
                reason=f"Response mentions competitor: {comp}.",
                action="block",
            )

    # 3. Must not make unauthorized promises
    promise_patterns = [
        r"guarante", r"100\s*%\s*(refund|money.?back)", r"promise",
        r"lifetime\s+warrant",
    ]
    for pattern in promise_patterns:
        if re.search(pattern, response_lower):
            return GuardrailResult(
                safe=False,
                reason="Response contains unauthorized guarantee language.",
                action="warn",
            )

    # 4. Price hallucination guard — prices must come from tool calls, not generated
    # This is checked at a higher level by comparing tool-returned prices

    return GuardrailResult(safe=True)


def sanitize_for_storage(message: str) -> str:
    """Remove PII before storing conversation in DB."""
    sanitized = message
    for pattern in PII_PATTERNS:
        sanitized = re.sub(pattern, "[REDACTED]", sanitized)
    return sanitized
