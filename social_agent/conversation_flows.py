"""
MakeinWood — Social Commerce Conversation Flows
Structured conversation templates, variant disambiguation, COD eligibility,
payment link generation, escalation, and edge-case handling.

Store type : Handcrafted wood products + service bookings
Regions    : IN (primary), AE/SA (MENA), US, EU, PK/BD (South Asia)
Payment map:
  IN  → card (Razorpay), UPI (Razorpay), COD (≤ ₹5 000)
  MENA→ card, Apple Pay (Stripe)
  US  → card, Apple Pay, Google Pay (Stripe)
  EU  → card, bank_transfer (Stripe)
  ALL → PayPal
"""
from __future__ import annotations

import re
import structlog
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = structlog.get_logger(__name__)


# ─────────────────────────────────────────────
# Region / Payment constants
# ─────────────────────────────────────────────

REGION_CURRENCY = {
    "IN": "INR", "AE": "AED", "SA": "AED",
    "US": "USD", "GB": "GBP",
    "DE": "EUR", "FR": "EUR", "IT": "EUR", "ES": "EUR", "NL": "EUR",
    "PK": "PKR", "BD": "BDT",
}

PAYMENT_METHODS_BY_REGION: dict[str, list[dict]] = {
    "IN": [
        {"method": "upi",  "label": "UPI (GPay / PhonePe)", "gateway": "razorpay"},
        {"method": "card", "label": "Credit / Debit Card",  "gateway": "razorpay"},
        {"method": "cod",  "label": "Cash on Delivery",     "gateway": "cod",
         "max_amount": 5000, "currency": "INR"},
    ],
    "MENA": [
        {"method": "card",      "label": "Credit / Debit Card", "gateway": "stripe"},
        {"method": "apple_pay", "label": "Apple Pay",           "gateway": "stripe"},
    ],
    "US": [
        {"method": "card",       "label": "Credit / Debit Card", "gateway": "stripe"},
        {"method": "apple_pay",  "label": "Apple Pay",           "gateway": "stripe"},
        {"method": "google_pay", "label": "Google Pay",          "gateway": "stripe"},
    ],
    "EU": [
        {"method": "card",          "label": "Credit / Debit Card", "gateway": "stripe"},
        {"method": "bank_transfer", "label": "Bank Transfer",       "gateway": "stripe"},
    ],
    "GLOBAL": [
        {"method": "paypal", "label": "PayPal", "gateway": "paypal"},
        {"method": "card",   "label": "Credit / Debit Card", "gateway": "stripe"},
    ],
}

COD_ELIGIBLE_COUNTRIES = {"IN", "AE", "SA", "PK", "BD"}
COD_MAX_ORDER_INR = 5000
COD_FEE_INR = 20
FREE_SHIPPING_THRESHOLD_INR = 2000
DEFAULT_SHIPPING_INR = 150
RETURN_WINDOW_DAYS = 7
EXCHANGE_WINDOW_DAYS = 15

COUNTRY_TO_REGION: dict[str, str] = {
    "IN": "IN", "AE": "MENA", "SA": "MENA",
    "US": "US", "GB": "EU",
    "DE": "EU", "FR": "EU", "IT": "EU", "ES": "EU", "NL": "EU",
    "PK": "IN", "BD": "IN",
}


def resolve_region(country_code: str) -> str:
    """Map a country code to its payment region."""
    return COUNTRY_TO_REGION.get(country_code.upper(), "GLOBAL")


def get_payment_methods(country_code: str) -> list[dict]:
    """Return available payment methods for a country."""
    region = resolve_region(country_code)
    return PAYMENT_METHODS_BY_REGION.get(region,
                                         PAYMENT_METHODS_BY_REGION["GLOBAL"])


def get_currency(country_code: str) -> str:
    return REGION_CURRENCY.get(country_code.upper(), "USD")


# ─────────────────────────────────────────────
# Variant Ambiguity Resolver
# ─────────────────────────────────────────────

class VariantResolver:
    """
    Handles the 2–4 option prompt when a product has multiple
    variants (wood type / size / finish) and the customer hasn't
    specified one.
    """

    @staticmethod
    def needs_resolution(product: dict) -> bool:
        """True if product has >1 variant and user hasn't chosen."""
        variants = product.get("variants", [])
        return len(variants) > 1

    @staticmethod
    def build_prompt(product: dict, axis: str = None) -> str:
        """
        Build a compact numbered prompt (max 4 options).
        axis: optional filter — 'size', 'wood_type', 'finish', 'color'
        """
        variants = product.get("variants", [])
        if not variants:
            return ""

        # Group by axis if specified, else show top 4
        if axis:
            variants = [v for v in variants if v.get("attribute") == axis]

        display = variants[:4]
        name = product.get("name", "this item")
        currency = product.get("currency", "INR")
        symbol = {"INR": "₹", "USD": "$", "AED": "AED ", "EUR": "€", "GBP": "£"}.get(
            currency, currency + " "
        )

        lines = [f"Which option would you like for *{name}*?\n"]
        for i, v in enumerate(display, 1):
            label = v.get("label") or v.get("value", "Option")
            price_delta = v.get("price_adjustment", 0)
            stock = "✅" if v.get("stock", 0) > 0 else "❌ Out of stock"
            price_note = f" (+{symbol}{price_delta})" if price_delta > 0 else ""
            lines.append(f"{i}. {label}{price_note}  {stock}")

        lines.append("\nReply with the number or name.")
        return "\n".join(lines)

    @staticmethod
    def resolve_choice(variants: list[dict], user_input: str) -> Optional[dict]:
        """
        Match user reply ("1", "walnut", "large") to a variant.
        Returns the matched variant dict or None.
        """
        text = user_input.strip().lower()

        # Numeric choice
        if text.isdigit():
            idx = int(text) - 1
            if 0 <= idx < len(variants[:4]):
                return variants[idx]
            return None

        # Fuzzy text match on label / value
        for v in variants:
            label = (v.get("label") or v.get("value", "")).lower()
            if text in label or label in text:
                return v

        return None


# ─────────────────────────────────────────────
# COD Eligibility Engine
# ─────────────────────────────────────────────

@dataclass
class CODResult:
    eligible: bool
    reason: str = ""
    fee: float = 0.0
    currency: str = "INR"


class CODEligibility:
    """
    Determines if Cash-on-Delivery is available for an order.
    """

    @staticmethod
    def check(country_code: str, order_total: float,
              currency: str = "INR",
              customer_cod_return_rate: float = 0.0,
              customer_cod_abuse: bool = False) -> CODResult:

        # Country check
        if country_code.upper() not in COD_ELIGIBLE_COUNTRIES:
            return CODResult(
                eligible=False,
                reason=f"COD is not available for delivery to {country_code.upper()}.",
            )

        # Amount check (in local or INR-equivalent)
        if currency == "INR" and order_total > COD_MAX_ORDER_INR:
            return CODResult(
                eligible=False,
                reason=f"COD is available only for orders up to ₹{COD_MAX_ORDER_INR:,}. "
                       f"Your order total is ₹{order_total:,.0f}.",
            )

        # Abuse check
        if customer_cod_abuse:
            return CODResult(
                eligible=False,
                reason="COD is temporarily unavailable for your account. "
                       "Please use online payment.",
            )

        # Return-rate check
        if customer_cod_return_rate >= 0.20:
            return CODResult(
                eligible=False,
                reason="COD is temporarily restricted. Please use online payment "
                       "to continue placing orders.",
            )

        return CODResult(
            eligible=True,
            fee=COD_FEE_INR if currency == "INR" else 0,
            currency=currency,
            reason="",
        )

    @staticmethod
    def format_message(result: CODResult, order_total: float) -> str:
        if result.eligible:
            total_with_fee = order_total + result.fee
            fee_note = f" (includes ₹{result.fee:.0f} COD fee)" if result.fee else ""
            return (
                f"✅ *Cash on Delivery* is available!\n"
                f"Total payable: ₹{total_with_fee:,.0f}{fee_note}\n"
                f"Pay when the courier delivers your order.\n\n"
                f"Shall I place the order with COD?"
            )
        return f"❌ {result.reason}\n\nWould you like to pay online instead?"


# ─────────────────────────────────────────────
# Payment Link Builder
# ─────────────────────────────────────────────

class PaymentLinkFlow:
    """Generates and explains payment links for online checkout."""

    EXPIRY_MINUTES = 30

    @staticmethod
    def choose_method_prompt(country_code: str) -> str:
        """Show available methods for the customer's region."""
        methods = get_payment_methods(country_code)
        lines = ["How would you like to pay?\n"]
        for i, m in enumerate(methods, 1):
            lines.append(f"{i}. {m['label']}")
        lines.append("\nReply with the number.")
        return "\n".join(lines)

    @staticmethod
    def match_method(country_code: str, user_input: str) -> Optional[dict]:
        """Resolve user's choice to a payment method dict."""
        methods = get_payment_methods(country_code)
        text = user_input.strip().lower()

        if text.isdigit():
            idx = int(text) - 1
            if 0 <= idx < len(methods):
                return methods[idx]
            return None

        # Text match
        for m in methods:
            if text in m["label"].lower() or text in m["method"]:
                return m
        return None

    @staticmethod
    def link_message(payment_url: str, expires_at: str,
                     total: float, currency: str) -> str:
        symbol = {"INR": "₹", "USD": "$", "AED": "AED ", "EUR": "€"}.get(
            currency, currency + " "
        )
        return (
            f"Here's your secure payment link 🔐\n\n"
            f"💰 Amount: {symbol}{total:,.0f}\n"
            f"🔗 {payment_url}\n\n"
            f"⏳ Link expires in {PaymentLinkFlow.EXPIRY_MINUTES} minutes.\n"
            f"Do NOT share this link with anyone.\n\n"
            f"Let me know once you've completed the payment!"
        )


# ─────────────────────────────────────────────
# Escalation Manager
# ─────────────────────────────────────────────

class EscalationTrigger(str, Enum):
    HUMAN_REQUEST = "human_request"
    LOW_CONFIDENCE = "low_confidence"
    FRUSTRATION = "frustration"
    COMPLAINT = "complaint"
    REFUND_REQUEST = "refund_request"
    LOOP_DETECTED = "loop_detected"
    TIMEOUT = "timeout"
    PAYMENT_FAILURE = "payment_failure"
    ABUSIVE_USER = "abusive_user"


class EscalationManager:
    """
    Detects when the AI should hand off to a human agent.
    """

    # Regex indicators
    _FRUSTRATION_PATTERNS = [
        r"talk\s+to\s+(a\s+)?human", r"real\s+person", r"agent\s+please",
        r"speak\s+to\s+(someone|manager)", r"this\s+is\s+(not|n'?t)\s+helpful",
        r"you\s+(are|'re)\s+(not|n'?t)\s+help", r"useless\s+bot",
        r"(stop|quit).*bot", r"i('?m| am)\s+(very\s+)?(frustrat|angry|upset|annoyed)",
        r"worst\s+(service|experience|support)", r"what\s+the\s+(hell|heck|f)",
    ]

    _REFUND_PATTERNS = [
        r"(want|need)\s+(a\s+)?refund", r"money\s+back", r"return\s+(the|my)\s+order",
        r"damaged\s+(item|product|order)", r"wrong\s+(item|product|order)",
        r"defective", r"broken\s+(on|when|item)",
    ]

    _COMPLAINT_PATTERNS = [
        r"(file|make|submit)\s+(a\s+)?complaint",
        r"consumer\s+(court|forum|protection)",
        r"report\s+(this|you|your)",
        r"(never|not)\s+(received|got|delivered)",
    ]

    @classmethod
    def detect(cls, message: str, ctx) -> Optional[EscalationTrigger]:
        """
        Scan a customer message + context for escalation signals.
        Returns an EscalationTrigger or None.
        """
        text = message.lower()

        # Explicit human request
        for p in cls._FRUSTRATION_PATTERNS:
            if re.search(p, text):
                return EscalationTrigger.HUMAN_REQUEST

        # Refund / return request
        for p in cls._REFUND_PATTERNS:
            if re.search(p, text):
                return EscalationTrigger.REFUND_REQUEST

        # Complaint
        for p in cls._COMPLAINT_PATTERNS:
            if re.search(p, text):
                return EscalationTrigger.COMPLAINT

        # Loop detection — same intent asked 3+ times in recent messages
        if ctx and hasattr(ctx, "metadata"):
            repeat = ctx.metadata.get("repeat_count", 0)
            if repeat >= 3:
                return EscalationTrigger.LOOP_DETECTED

        # Payment failure retry exhaustion
        if ctx and ctx.metadata.get("payment_failure_count", 0) >= 2:
            return EscalationTrigger.PAYMENT_FAILURE

        return None

    @staticmethod
    def handoff_message(trigger: EscalationTrigger, channel: str = "whatsapp") -> str:
        """Human-friendly hand-off message keyed by trigger."""
        base = {
            EscalationTrigger.HUMAN_REQUEST: (
                "Absolutely — let me connect you with a team member right away.\n"
                "A real person will continue this conversation shortly. 🙏"
            ),
            EscalationTrigger.FRUSTRATION: (
                "I'm sorry for the inconvenience. Let me get a team member "
                "to help you directly. Someone will be with you shortly."
            ),
            EscalationTrigger.REFUND_REQUEST: (
                "I understand you'd like a refund. Let me connect you with "
                "our support team — they'll take care of this quickly.\n\n"
                "📋 Please keep your order number handy."
            ),
            EscalationTrigger.COMPLAINT: (
                "I'm sorry about your experience. I'm passing this to our "
                "customer care team who can address your concern properly."
            ),
            EscalationTrigger.LOOP_DETECTED: (
                "It seems I'm not giving you the right answers. "
                "Let me get a human expert to help — one moment please."
            ),
            EscalationTrigger.PAYMENT_FAILURE: (
                "I see the payment didn't go through. Let me connect you "
                "with our team to sort this out. Hang tight! 🙏"
            ),
            EscalationTrigger.ABUSIVE_USER: (
                "I want to help, but I'm unable to continue this conversation "
                "in its current tone. A supervisor will follow up with you."
            ),
        }
        return base.get(trigger, base[EscalationTrigger.HUMAN_REQUEST])


# ─────────────────────────────────────────────
# Edge-Case Response Templates
# ─────────────────────────────────────────────

class EdgeCaseResponses:
    """
    Pre-built responses for common edge-case scenarios
    so the LLM can reference them for consistency.
    """

    @staticmethod
    def out_of_stock(product_name: str, has_similar: bool = False) -> str:
        msg = (
            f"Oh no — *{product_name}* is currently out of stock. 😔\n"
            f"We restock handcrafted items weekly."
        )
        if has_similar:
            msg += (
                "\n\nI found some similar items you might love — "
                "want me to show you?"
            )
        else:
            msg += (
                "\n\nWould you like me to notify you when it's back, "
                "or can I help you find something else?"
            )
        return msg

    @staticmethod
    def delivery_restriction(country: str) -> str:
        return (
            f"Unfortunately, we don't currently ship to *{country}*.\n\n"
            f"We deliver to India 🇮🇳, UAE 🇦🇪, Saudi Arabia 🇸🇦, "
            f"USA 🇺🇸, and select EU countries.\n\n"
            f"Would you like to explore options for a supported region?"
        )

    @staticmethod
    def return_policy() -> str:
        return (
            f"📦 *Our Return Policy*\n\n"
            f"• Returns accepted within *{RETURN_WINDOW_DAYS} days* of delivery\n"
            f"• Exchanges within *{EXCHANGE_WINDOW_DAYS} days*\n"
            f"• Items must be unused and in original packaging\n"
            f"• Refund processed to original payment method\n"
            f"• Custom/personalized items are non-returnable\n\n"
            f"Need to start a return? Share your order number (MIW-…) "
            f"and I'll connect you with our returns team."
        )

    @staticmethod
    def discount_request(has_active_promo: bool = False,
                         promo_code: str = None,
                         promo_description: str = None) -> str:
        if has_active_promo and promo_code:
            return (
                f"Great news! 🎉 We have an active offer:\n\n"
                f"🏷️ Use code *{promo_code}* — {promo_description}\n\n"
                f"Want me to apply it to your order?"
            )
        return (
            "We don't have a discount available right now, but keep an eye "
            "on our Instagram and WhatsApp for flash sales! 🌿\n\n"
            "Meanwhile, orders over ₹2,000 qualify for *free shipping*. "
            "Shall I help you find more items to add?"
        )

    @staticmethod
    def abusive_user_warning(strike: int) -> str:
        """Graduated response: 1 = gentle, 2 = firm, 3+ = terminate."""
        if strike <= 1:
            return (
                "I'm here to help! Let's keep our chat respectful "
                "so I can assist you better. 🙏\n\n"
                "What can I help you with?"
            )
        elif strike == 2:
            return (
                "I understand you may be frustrated, and I want to help. "
                "However, I'm unable to continue if the language remains inappropriate.\n\n"
                "Let me know how I can assist, or I can connect you with a team member."
            )
        else:
            return (
                "I'm unable to continue this conversation. "
                "A supervisor will review and follow up with you. "
                "Thank you for your patience."
            )

    @staticmethod
    def shipping_info(subtotal: float, currency: str = "INR") -> str:
        if currency == "INR":
            if subtotal >= FREE_SHIPPING_THRESHOLD_INR:
                return "🚚 *Free shipping* on your order! (over ₹2,000)"
            gap = FREE_SHIPPING_THRESHOLD_INR - subtotal
            return (
                f"📦 Shipping: ₹{DEFAULT_SHIPPING_INR}\n"
                f"💡 Add ₹{gap:,.0f} more for *free shipping*!"
            )
        return "📦 Shipping will be calculated at checkout based on your location."


# ─────────────────────────────────────────────
# Example Conversations (10 Flows)
# ─────────────────────────────────────────────

EXAMPLE_CONVERSATIONS = [
    # ──────────── 1. Happy-path: Browse → Buy (India, UPI) ────────────
    {
        "id": "conv_01_browse_buy_upi",
        "title": "Happy path — Browse, add to cart, UPI payment (India)",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "Hi! Do you have any wooden cutting boards?",
                "agent": (
                    "Hey there! 🌿 Welcome to MakeinWood. Let me search "
                    "our cutting board collection for you…"
                ),
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "wooden cutting board", "category": "kitchenware"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p1", "name": "Walnut End-Grain Cutting Board",
                         "price": 2800, "currency": "INR", "in_stock": True},
                        {"id": "p2", "name": "Teak Edge-Grain Chopping Board",
                         "price": 1950, "currency": "INR", "in_stock": True},
                    ],
                    "total": 2,
                },
                "follow_up": (
                    "Here's what we have! 🪵\n\n"
                    "1. *Walnut End-Grain Cutting Board* — ₹2,800\n"
                    "2. *Teak Edge-Grain Chopping Board* — ₹1,950\n\n"
                    "Both are handcrafted and food-safe. Which one catches your eye?"
                ),
            },
            {
                "customer": "I'll take the walnut one",
                "agent": "",
                "tool_call": {
                    "name": "get_product_details",
                    "args": {"product_id": "p1"},
                },
                "tool_result": {
                    "id": "p1", "name": "Walnut End-Grain Cutting Board",
                    "price": 2800, "currency": "INR", "stock": 8,
                    "variants": [
                        {"attribute": "size", "label": "Medium (12×9″)", "value": "medium",
                         "price_adjustment": 0, "stock": 5},
                        {"attribute": "size", "label": "Large (16×12″)", "value": "large",
                         "price_adjustment": 600, "stock": 3},
                    ],
                },
                "follow_up": (
                    "Great choice! The Walnut End-Grain Cutting Board comes in two sizes:\n\n"
                    "1. Medium (12×9″) — ₹2,800 ✅\n"
                    "2. Large (16×12″) — ₹3,400 (+₹600) ✅\n\n"
                    "Which size would you prefer?"
                ),
            },
            {
                "customer": "Medium",
                "agent": (
                    "Perfect! 🛒 Added:\n\n"
                    "*Walnut End-Grain Cutting Board (Medium)* — ₹2,800\n"
                    "🚚 Free shipping (order over ₹2,000)\n\n"
                    "Ready to check out? I can send you a payment link."
                ),
                "tool_call": {
                    "name": "add_to_cart",
                    "args": {"product_id": "p1", "variant": "medium", "qty": 1},
                },
            },
            {
                "customer": "Yes please",
                "agent": "How would you like to pay?\n\n1. UPI (GPay / PhonePe)\n2. Credit / Debit Card\n3. Cash on Delivery\n\nReply with the number.",
            },
            {
                "customer": "1",
                "agent": "",
                "tool_call": {
                    "name": "create_order",
                    "args": {"payment_method": "upi", "gateway": "razorpay"},
                },
                "tool_result": {
                    "order_id": "ord_abc", "order_number": "MIW-20260216-0042",
                    "total": 2800, "currency": "INR",
                },
                "follow_up": "",
                "next_tool_call": {
                    "name": "create_payment_link",
                    "args": {"order_id": "ord_abc"},
                },
                "next_tool_result": {
                    "payment_url": "https://pay.makeinwood.com/l/xyz123",
                    "expires_at": "2026-02-16T15:30:00Z",
                },
                "final_response": (
                    "Here's your secure payment link 🔐\n\n"
                    "💰 Amount: ₹2,800\n"
                    "🔗 https://pay.makeinwood.com/l/xyz123\n\n"
                    "⏳ Link expires in 30 minutes.\n"
                    "Do NOT share this link with anyone.\n\n"
                    "Let me know once you've completed the payment!"
                ),
            },
        ],
    },

    # ──────────── 2. COD Order (India, eligible) ────────────
    {
        "id": "conv_02_cod_eligible",
        "title": "COD order — eligible Indian customer",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "I want to order the teak spice rack. COD please.",
                "agent": "Let me check that product and COD availability for you…",
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "teak spice rack"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p5", "name": "Teak Wall Spice Rack",
                         "price": 1450, "currency": "INR", "in_stock": True},
                    ],
                    "total": 1,
                },
            },
            {
                "customer": "",
                "agent": "",
                "tool_call": {
                    "name": "check_cod_eligibility",
                    "args": {"country": "IN", "order_total": 1450, "currency": "INR"},
                },
                "tool_result": {"eligible": True, "fee": 20, "currency": "INR"},
                "follow_up": (
                    "✅ *Cash on Delivery* is available!\n\n"
                    "🪵 Teak Wall Spice Rack — ₹1,450\n"
                    "📦 Shipping: ₹150\n"
                    "💵 COD fee: ₹20\n"
                    "━━━━━━━━━━━━━━━\n"
                    "Total payable: *₹1,620*\n\n"
                    "I'll need your delivery address to place the order. "
                    "Could you share your full address with pincode?"
                ),
            },
            {
                "customer": "42 MG Road, Kochi 682016, Kerala",
                "agent": (
                    "Got it! 📍 Delivering to:\n"
                    "42 MG Road, Kochi — 682016, Kerala\n\n"
                    "Your order *MIW-20260216-0043* has been placed! 🎉\n"
                    "Pay ₹1,620 when the courier delivers.\n\n"
                    "You'll receive tracking updates on WhatsApp. "
                    "Is there anything else I can help with?"
                ),
                "tool_call": {
                    "name": "create_order",
                    "args": {
                        "payment_method": "cod", "gateway": "cod",
                        "address": "42 MG Road, Kochi 682016, Kerala",
                    },
                },
            },
        ],
    },

    # ──────────── 3. COD Rejected (over limit) ────────────
    {
        "id": "conv_03_cod_rejected",
        "title": "COD rejected — order exceeds ₹5,000 limit",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "I want the custom dining table, COD",
                "agent": "",
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "custom dining table"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p10", "name": "Custom Oak Dining Table (6-seater)",
                         "price": 45000, "currency": "INR", "in_stock": True},
                    ],
                    "total": 1,
                },
                "follow_up": (
                    "The *Custom Oak Dining Table* is ₹45,000 — a beautiful piece! 🪵\n\n"
                    "❌ However, COD is available only for orders up to ₹5,000.\n\n"
                    "Would you like to pay online instead? "
                    "We accept UPI (GPay/PhonePe), cards, and more. "
                    "I'll send you a secure payment link."
                ),
            },
        ],
    },

    # ──────────── 4. MENA Customer — Card Payment ────────────
    {
        "id": "conv_04_mena_card",
        "title": "UAE customer — card payment via Stripe",
        "channel": "instagram",
        "region": "MENA",
        "turns": [
            {
                "customer": "Do you ship to Dubai? I want the rosewood jewelry box",
                "agent": (
                    "Yes, we ship to the UAE! 🇦🇪 Let me find that for you…"
                ),
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "rosewood jewelry box"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p7", "name": "Rosewood Jewelry Box",
                         "price": 3200, "currency": "INR", "in_stock": True},
                    ],
                    "total": 1,
                },
                "follow_up": (
                    "Found it! ✨\n\n"
                    "*Rosewood Jewelry Box* — AED 145 (approx.)\n"
                    "Handcarved with velvet lining.\n\n"
                    "How would you like to pay?\n"
                    "1. Credit / Debit Card\n"
                    "2. Apple Pay\n\n"
                    "Reply with the number."
                ),
            },
            {
                "customer": "Apple Pay",
                "agent": "",
                "tool_call": {
                    "name": "create_order",
                    "args": {"payment_method": "apple_pay", "gateway": "stripe"},
                },
                "tool_result": {
                    "order_id": "ord_uae1", "order_number": "MIW-20260216-0044",
                },
                "next_tool_call": {
                    "name": "create_payment_link",
                    "args": {"order_id": "ord_uae1"},
                },
                "next_tool_result": {
                    "payment_url": "https://pay.makeinwood.com/l/uae789",
                    "expires_at": "2026-02-16T16:00:00Z",
                },
                "final_response": (
                    "Here's your secure payment link 🔐\n\n"
                    "💰 Amount: AED 145\n"
                    "🔗 https://pay.makeinwood.com/l/uae789\n\n"
                    "⏳ Link expires in 30 minutes.\n"
                    "Apple Pay will be available on the payment page.\n\n"
                    "Let me know once you've completed the payment!"
                ),
            },
        ],
    },

    # ──────────── 5. Variant Ambiguity (2-option prompt) ────────────
    {
        "id": "conv_05_variant_ambiguity",
        "title": "Variant ambiguity — wood type selection",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "I want the serving tray",
                "agent": "",
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "serving tray"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p8", "name": "Handcrafted Serving Tray",
                         "price": 1800, "currency": "INR", "in_stock": True},
                    ],
                    "total": 1,
                },
            },
            {
                "customer": "",
                "agent": "",
                "tool_call": {
                    "name": "get_product_details",
                    "args": {"product_id": "p8"},
                },
                "tool_result": {
                    "id": "p8", "name": "Handcrafted Serving Tray",
                    "price": 1800, "currency": "INR", "stock": 12,
                    "variants": [
                        {"attribute": "wood_type", "label": "Sheesham (Natural)",
                         "value": "sheesham", "price_adjustment": 0, "stock": 7},
                        {"attribute": "wood_type", "label": "Mango Wood (Rustic)",
                         "value": "mango", "price_adjustment": 0, "stock": 5},
                        {"attribute": "wood_type", "label": "Walnut (Premium)",
                         "value": "walnut", "price_adjustment": 400, "stock": 3},
                    ],
                },
                "follow_up": (
                    "The *Handcrafted Serving Tray* comes in three wood types:\n\n"
                    "1. Sheesham (Natural) — ₹1,800 ✅\n"
                    "2. Mango Wood (Rustic) — ₹1,800 ✅\n"
                    "3. Walnut (Premium) — ₹2,200 (+₹400) ✅\n\n"
                    "Reply with the number or name."
                ),
            },
            {
                "customer": "Walnut",
                "agent": (
                    "Excellent taste! 🪵 Added:\n\n"
                    "*Handcrafted Serving Tray (Walnut)* — ₹2,200\n"
                    "🚚 Free shipping!\n\n"
                    "Ready to check out, or want to browse more?"
                ),
                "tool_call": {
                    "name": "add_to_cart",
                    "args": {"product_id": "p8", "variant": "walnut", "qty": 1},
                },
            },
        ],
    },

    # ──────────── 6. Out of Stock ────────────
    {
        "id": "conv_06_out_of_stock",
        "title": "Out-of-stock product handling",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "Do you have the olive wood mortar and pestle?",
                "agent": "",
                "tool_call": {
                    "name": "search_products",
                    "args": {"query": "olive wood mortar pestle"},
                },
                "tool_result": {
                    "products": [
                        {"id": "p12", "name": "Olive Wood Mortar & Pestle",
                         "price": 2100, "currency": "INR", "in_stock": False},
                    ],
                    "total": 1,
                },
                "follow_up": (
                    "Oh no — *Olive Wood Mortar & Pestle* is currently out of stock. 😔\n"
                    "We restock handcrafted items weekly.\n\n"
                    "I found some similar items you might love:\n"
                    "• *Acacia Wood Mortar & Pestle* — ₹1,800 ✅\n"
                    "• *Teak Herb Crusher* — ₹1,450 ✅\n\n"
                    "Would you like to see one of these, "
                    "or shall I notify you when the olive wood version is back?"
                ),
            },
        ],
    },

    # ──────────── 7. Delivery Restriction ────────────
    {
        "id": "conv_07_delivery_restriction",
        "title": "Delivery not available to customer's country",
        "channel": "instagram",
        "region": "GLOBAL",
        "turns": [
            {
                "customer": "I'm in Japan, can you ship here?",
                "agent": (
                    "Unfortunately, we don't currently ship to *Japan*.\n\n"
                    "We deliver to India 🇮🇳, UAE 🇦🇪, Saudi Arabia 🇸🇦, "
                    "USA 🇺🇸, and select EU countries.\n\n"
                    "If you have a forwarding address in one of those regions, "
                    "I'd be happy to help you order! Otherwise, we're actively "
                    "expanding — follow us for updates. 🌿"
                ),
            },
        ],
    },

    # ──────────── 8. Order Tracking ────────────
    {
        "id": "conv_08_order_tracking",
        "title": "Customer tracks an existing order",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "Where is my order MIW-20260210-0031?",
                "agent": "Let me check that for you…",
                "tool_call": {
                    "name": "track_order",
                    "args": {"order_number": "MIW-20260210-0031"},
                },
                "tool_result": {
                    "order_number": "MIW-20260210-0031",
                    "status": "shipped",
                    "payment_status": "paid",
                    "total": 3400,
                    "tracking": "DTDC987654321",
                    "carrier": "DTDC",
                },
                "follow_up": (
                    "Here's your order update! 📦\n\n"
                    "Order: *MIW-20260210-0031*\n"
                    "Status: *Shipped* ✅\n"
                    "Carrier: DTDC\n"
                    "Tracking: DTDC987654321\n\n"
                    "You can track it here: https://www.dtdc.in/track/DTDC987654321\n\n"
                    "Expected delivery in 3–5 business days. "
                    "Anything else I can help with?"
                ),
            },
        ],
    },

    # ──────────── 9. Discount Code Request ────────────
    {
        "id": "conv_09_discount_request",
        "title": "Customer asks for a discount",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "Any discounts available? The price is a bit high",
                "agent": "",
                "tool_call": {
                    "name": "check_active_promotions",
                    "args": {},
                },
                "tool_result": {
                    "has_active": True,
                    "code": "WOOD15",
                    "description": "15% off on all kitchenware (valid until Feb 28)",
                    "type": "percentage",
                    "value": 15,
                },
                "follow_up": (
                    "Great news! 🎉 We have an active offer:\n\n"
                    "🏷️ Use code *WOOD15* — 15% off on all kitchenware "
                    "(valid until Feb 28)\n\n"
                    "Want me to apply it to your order?"
                ),
            },
            {
                "customer": "Yes!",
                "agent": "",
                "tool_call": {
                    "name": "apply_discount",
                    "args": {"code": "WOOD15"},
                },
                "tool_result": {
                    "applied": True, "discount_amount": 420,
                    "new_total": 2380, "currency": "INR",
                },
                "follow_up": (
                    "Done! ✅ Discount applied:\n\n"
                    "Subtotal: ₹2,800\n"
                    "Discount (WOOD15): -₹420\n"
                    "━━━━━━━━━━━━━━━\n"
                    "New total: *₹2,380*\n"
                    "🚚 Free shipping!\n\n"
                    "Ready to check out?"
                ),
            },
        ],
    },

    # ──────────── 10. Escalation — Frustrated Customer ────────────
    {
        "id": "conv_10_escalation",
        "title": "Frustrated customer — escalation to human",
        "channel": "whatsapp",
        "region": "IN",
        "turns": [
            {
                "customer": "I received the wrong item! This is NOT what I ordered!",
                "agent": (
                    "I'm really sorry about that! 😔 That's not the experience "
                    "we want for you.\n\n"
                    "Let me connect you with our support team who can "
                    "arrange a replacement or refund right away.\n\n"
                    "📋 Could you share:\n"
                    "• Your order number (MIW-…)\n"
                    "• A photo of what you received\n\n"
                    "A team member will respond within 30 minutes."
                ),
                "tool_call": {
                    "name": "escalate_to_human",
                    "args": {"reason": "Customer received wrong item — needs replacement/refund"},
                },
            },
            {
                "customer": "I want to talk to a real person NOW",
                "agent": (
                    "Absolutely — let me connect you with a team member right away.\n"
                    "A real person will continue this conversation shortly. 🙏\n\n"
                    "Your case has been flagged as urgent."
                ),
                "tool_call": {
                    "name": "escalate_to_human",
                    "args": {"reason": "Customer explicitly requesting human agent — urgent"},
                },
            },
        ],
    },
]


# ─────────────────────────────────────────────
# Conversation Flow Prompt Injection
# ─────────────────────────────────────────────

def build_flow_context(ctx) -> str:
    """
    Generate a dynamic system-prompt addendum based on the
    current conversation context (region, state, cart, etc.).
    """
    parts: list[str] = []

    # Region-specific payment guidance
    country = getattr(ctx, "country_code", "IN") or "IN"
    currency = get_currency(country)
    methods = get_payment_methods(country)
    method_names = ", ".join(m["label"] for m in methods)

    parts.append(
        f"CUSTOMER REGION: {country} | Currency: {currency}\n"
        f"Available payment methods: {method_names}"
    )

    # COD guidance
    if country.upper() in COD_ELIGIBLE_COUNTRIES:
        parts.append(
            f"COD is available in {country} for orders ≤ ₹{COD_MAX_ORDER_INR:,} INR "
            f"(+₹{COD_FEE_INR} COD fee). Check eligibility before offering."
        )
    else:
        parts.append("COD is NOT available in this region. Offer online payment only.")

    # Shipping
    parts.append(
        f"Free shipping on orders ≥ ₹{FREE_SHIPPING_THRESHOLD_INR:,}. "
        f"Standard shipping: ₹{DEFAULT_SHIPPING_INR}."
    )

    # Return policy
    parts.append(
        f"Returns: {RETURN_WINDOW_DAYS} days. Exchanges: {EXCHANGE_WINDOW_DAYS} days. "
        f"Custom items non-returnable."
    )

    # Cart state
    cart = getattr(ctx, "cart_items", [])
    if cart:
        items_summary = "; ".join(
            f"{item.get('name', 'item')} ×{item.get('qty', 1)}" for item in cart
        )
        parts.append(f"CART: {items_summary}")

    return "\n".join(parts)
