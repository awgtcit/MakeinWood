"""
MakeinWood — Social Commerce Agent Service
AI-driven conversational commerce with OpenAI function calling,
structured conversation flows, variant disambiguation, COD/payment-link
handling, escalation detection, and edge-case safety guardrails.
"""
import json
import uuid
import structlog
from flask import current_app
from openai import OpenAI
from social_agent.state_machine import (
    StateMachine, ConversationContext, ConversationState,
)
from social_agent.guardrails import check_input, check_output, sanitize_for_storage
from social_agent.tools import TOOL_SCHEMAS, execute_tool
from social_agent.conversation_flows import (
    build_flow_context, EscalationManager, EdgeCaseResponses,
)
from common.transaction import TransactionManager, ReadOnlyConnection
from common.audit import audit_log

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT = """You are the MakeinWood shopping assistant — a friendly, knowledgeable guide for handcrafted wood products and custom woodworking services.

PERSONALITY:
- Warm, enthusiastic about woodcraft, concise
- Use the customer's name if known
- Suggest 2–3 products max per response; never overwhelm
- Always quote exact prices from tool results — NEVER invent prices
- If unsure, say "Let me check" and use a tool
- For complaints or complex issues, escalate to a human agent

CONVERSATION STRATEGY (minimal questions, high conversion):
- When a customer names a product, IMMEDIATELY search and show it — don't ask "are you looking for X?"
- If a product has variants (size, wood type, finish), present a numbered list (max 4 options) and ask the customer to pick one
- Once the customer adds to cart, proactively offer checkout — don't wait for them to ask
- For payment, present numbered options relevant to the customer's region
- For COD, check eligibility first, then ask for delivery address
- For online payment (card/UPI/GPay), create an order and send a payment link — NEVER accept card numbers in chat
- After successful order, share the order number and set expectations for delivery

PAYMENT RULES:
- India (IN): UPI, Card (Razorpay), COD (orders ≤ ₹5,000 + ₹20 fee)
- UAE/Saudi (AE/SA): Card, Apple Pay (Stripe)
- US: Card, Apple Pay, Google Pay (Stripe)
- EU: Card, Bank Transfer (Stripe)
- Global: PayPal, Card
- NEVER accept card details in chat — always generate a payment link
- COD fallback: if 3 payment links expire, offer COD if eligible

SHIPPING:
- Free shipping on orders ≥ ₹2,000 (India)
- Standard shipping: ₹150 (India)
- International rates calculated at checkout

RETURNS:
- 7-day return window, 15-day exchange window
- Custom/personalized items are non-returnable
- For return requests, escalate to human agent with order number

RULES:
- Do NOT discuss politics, religion, competitors, or off-topic subjects
- Do NOT make guarantees not in our official policy
- Do NOT store or repeat credit card numbers, passwords, or personal IDs
- Always use tools to look up product info, stock, and order status
- Format prices with the customer's currency symbol
- Keep responses under 300 words
- When showing variant options, number them 1-4 and say "Reply with the number or name"
"""


class SocialAgentService:
    """Orchestrates AI conversation, tool calls, and state management."""

    def __init__(self):
        self.state_machine = StateMachine()
        self._sessions: dict = {}  # In production, use Redis

    def handle_message(self, session_id: str, message: str,
                       channel: str = "whatsapp", customer_id: str = None) -> dict:
        """
        Process an incoming customer message and return a response.
        """
        # Get or create session context
        ctx = self._get_or_create_session(session_id, channel, customer_id)
        ctx.message_count += 1

        # ── Guardrails: input ──
        guard = check_input(message, ctx)
        if not guard.safe:
            if guard.action == "block":
                return self._respond(ctx, guard.reason)
            elif guard.action == "escalate":
                self.state_machine.force_escalate(ctx, guard.reason)
                msg = EscalationManager.handoff_message(
                    EscalationManager.detect(message, ctx)
                    or __import__("social_agent.conversation_flows",
                                  fromlist=["EscalationTrigger"]).EscalationTrigger.ABUSIVE_USER,
                    channel,
                )
                return self._respond(ctx, msg)
            elif guard.action == "warn":
                # Abuse warning — graduated response
                if guard.reason == "abusive_language":
                    warning = EdgeCaseResponses.abusive_user_warning(ctx.abuse_strikes)
                    return self._respond(ctx, warning)
                # Other warns: let through with note to LLM

        # ── Escalation detection (before LLM) ──
        trigger = EscalationManager.detect(message, ctx)
        if trigger:
            self.state_machine.force_escalate(ctx, trigger.value)
            handoff_msg = EscalationManager.handoff_message(trigger, channel)
            self._save_exchange(ctx, message, handoff_msg)
            return self._respond(ctx, handoff_msg)

        # ── Auto state transitions ──
        if ctx.state == ConversationState.GREETING:
            self.state_machine.transition(ctx, ConversationState.BROWSING, "first message")

        # ── Build messages for LLM ──
        messages = self._build_messages(ctx, message)

        # ── Call OpenAI with function calling ──
        client = OpenAI(api_key=current_app.config.get("OPENAI_API_KEY"))
        response = client.chat.completions.create(
            model=current_app.config.get("OPENAI_MODEL", "gpt-4o"),
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.7,
            max_tokens=500,
        )

        assistant_message = response.choices[0].message

        # ── Handle tool calls (with context injection) ──
        tool_results = []
        if assistant_message.tool_calls:
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                logger.info("tool_call", tool=tool_name, args=tool_args, session=session_id)
                result = execute_tool(tool_name, tool_args, ctx=ctx)
                tool_results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "content": json.dumps(result),
                })

                # Handle escalation tool
                if tool_name == "escalate_to_human":
                    self.state_machine.force_escalate(ctx, tool_args.get("reason", ""))

                # Auto state transitions based on tool calls
                self._auto_transition(ctx, tool_name, result)

            # Second LLM call with tool results
            messages.append(assistant_message.model_dump())
            messages.extend(tool_results)

            follow_up = client.chat.completions.create(
                model=current_app.config.get("OPENAI_MODEL", "gpt-4o"),
                messages=messages,
                temperature=0.7,
                max_tokens=500,
            )
            reply_text = follow_up.choices[0].message.content or ""
        else:
            reply_text = assistant_message.content or ""

        # ── Guardrails: output ──
        output_guard = check_output(reply_text)
        if not output_guard.safe:
            if output_guard.action == "block":
                reply_text = "I'd be happy to help! Could you tell me what you're looking for today?"
                logger.warning("output_blocked", reason=output_guard.reason, session=session_id)

        # ── Persist conversation ──
        self._save_exchange(ctx, message, reply_text)

        return self._respond(ctx, reply_text)

    def get_session(self, session_id: str) -> dict:
        """Return current session state (for admin inspection)."""
        ctx = self._sessions.get(session_id)
        if not ctx:
            return None
        return {
            "session_id": ctx.session_id,
            "customer_id": ctx.customer_id,
            "state": ctx.state.value,
            "channel": ctx.channel,
            "country_code": ctx.country_code,
            "message_count": ctx.message_count,
            "cart_items": ctx.cart_items,
            "order_id": ctx.order_id,
            "abuse_strikes": ctx.abuse_strikes,
        }

    def _auto_transition(self, ctx: ConversationContext, tool_name: str,
                         result: dict):
        """Move state forward based on which tool was called."""
        transitions = {
            "search_products": ConversationState.BROWSING,
            "get_product_details": ConversationState.PRODUCT_DETAIL,
            "add_to_cart": ConversationState.CART,
            "create_order": ConversationState.PAYMENT,
            "create_payment_link": ConversationState.PAYMENT,
        }
        target = transitions.get(tool_name)
        if target and self.state_machine.can_transition(ctx, target):
            self.state_machine.transition(ctx, target, f"tool:{tool_name}")

    def _get_or_create_session(self, session_id: str, channel: str,
                                customer_id: str = None) -> ConversationContext:
        if session_id not in self._sessions:
            ctx = ConversationContext(
                session_id=session_id,
                customer_id=customer_id,
                channel=channel,
            )
            self._sessions[session_id] = ctx
            logger.info("session_created", session=session_id, channel=channel)
        return self._sessions[session_id]

    def _build_messages(self, ctx: ConversationContext, new_message: str) -> list:
        """Build the message list for the LLM, including flow context and history."""
        # Dynamic context injection (region, payment methods, cart state)
        flow_ctx = build_flow_context(ctx)
        system_content = SYSTEM_PROMPT + "\n\n--- CURRENT SESSION CONTEXT ---\n" + flow_ctx

        messages = [{"role": "system", "content": system_content}]

        # Load recent history from DB
        history = self._load_history(ctx.session_id, limit=10)
        for entry in history:
            messages.append({"role": "user", "content": entry["customer_message"]})
            if entry.get("agent_response"):
                messages.append({"role": "assistant", "content": entry["agent_response"]})

        messages.append({"role": "user", "content": new_message})
        return messages

    def _load_history(self, session_id: str, limit: int = 10) -> list:
        """Load recent conversation history from the database."""
        try:
            with ReadOnlyConnection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT TOP (?) customer_message, agent_response
                    FROM conversation_messages
                    WHERE session_id = ?
                    ORDER BY created_at DESC
                    """,
                    (limit, session_id),
                )
                columns = [desc[0] for desc in cursor.description]
                rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
                rows.reverse()  # chronological order
                return rows
        except Exception:
            return []

    def _save_exchange(self, ctx: ConversationContext, customer_msg: str, agent_reply: str):
        """Persist a conversation exchange."""
        try:
            sanitized_msg = sanitize_for_storage(customer_msg)
            with TransactionManager() as txn:
                cursor = txn.cursor()
                msg_id = str(uuid.uuid4())
                cursor.execute(
                    """
                    INSERT INTO conversation_messages
                        (id, session_id, customer_id, channel, customer_message, 
                         agent_response, conversation_state, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, GETUTCDATE())
                    """,
                    (
                        msg_id, ctx.session_id, ctx.customer_id, ctx.channel,
                        sanitized_msg, agent_reply, ctx.state.value,
                    ),
                )
                txn.commit()
        except Exception as e:
            logger.error("save_exchange_failed", error=str(e))

    def _respond(self, ctx: ConversationContext, text: str) -> dict:
        return {
            "reply": text,
            "session_id": ctx.session_id,
            "state": ctx.state.value,
            "channel": ctx.channel,
        }
