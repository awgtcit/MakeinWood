"""
MakeinWood — Social Agent Tool Definitions
Tools the AI agent can call (OpenAI function-calling style).
Covers: search, product details, stock, cart, COD, discounts,
        payment links, order creation, tracking, and escalation.
"""
import uuid
import structlog
from products.repository import ProductRepository
from orders.repository import OrderRepository
from payments.services import PaymentService
from common.transaction import ReadOnlyConnection, TransactionManager

logger = structlog.get_logger(__name__)

product_repo = ProductRepository()
order_repo = OrderRepository()
payment_service = PaymentService()


# ──────────────────────────────────────────────
# Tool definitions for OpenAI function calling
# ──────────────────────────────────────────────

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search the MakeinWood product catalog by keyword, category, or price range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword"},
                    "category": {"type": "string", "description": "Product category slug"},
                    "min_price": {"type": "number", "description": "Minimum price filter"},
                    "max_price": {"type": "number", "description": "Maximum price filter"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_details",
            "description": "Get full details for a specific product including variants, dimensions, and material.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string", "description": "Product UUID"},
                    "slug": {"type": "string", "description": "Product URL slug"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_stock",
            "description": "Check if a product is in stock and available quantity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string", "description": "Product UUID"},
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_cart",
            "description": "Add a product (with optional variant) to the customer's session cart.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string", "description": "Product UUID"},
                    "variant": {"type": "string", "description": "Variant value (e.g. 'walnut', 'large')"},
                    "qty": {"type": "integer", "description": "Quantity to add (default 1)"},
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_cod_eligibility",
            "description": "Check whether Cash on Delivery is available for this order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "country": {"type": "string", "description": "2-letter country code (e.g. IN, AE)"},
                    "order_total": {"type": "number", "description": "Order total amount"},
                    "currency": {"type": "string", "description": "Currency code (e.g. INR)"},
                },
                "required": ["country", "order_total", "currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_active_promotions",
            "description": "Look up any currently active discount codes or promotions.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "apply_discount",
            "description": "Apply a discount/promo code to the current cart or order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Discount code (e.g. WOOD15)"},
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_order",
            "description": "Create a draft order from the current cart with the chosen payment method.",
            "parameters": {
                "type": "object",
                "properties": {
                    "payment_method": {"type": "string",
                                       "description": "Payment method: upi, card, cod, apple_pay, google_pay, paypal, bank_transfer"},
                    "gateway": {"type": "string", "description": "Gateway: razorpay, stripe, cod, paypal"},
                    "address": {"type": "string", "description": "Delivery address (for COD / known address)"},
                },
                "required": ["payment_method", "gateway"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_payment_link",
            "description": "Generate a secure, time-limited payment link for an order. Never accept card details in chat.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Order UUID"},
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "track_order",
            "description": "Get the current status and tracking info for an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string", "description": "Order number (MIW-...)"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Escalate the conversation to a human support agent. Use when: customer asks for a real person, expresses strong frustration, requests refund/return, or the AI is unsure.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Reason for escalation"},
                    "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"],
                                 "description": "Escalation priority level"},
                },
                "required": ["reason"],
            },
        },
    },
]


# ──────────────────────────────────────────────
# Tool implementations
# ──────────────────────────────────────────────

def execute_tool(tool_name: str, arguments: dict, ctx=None) -> dict:
    """Route a tool call to its implementation. Returns JSON-serializable result."""
    handlers = {
        "search_products": _search_products,
        "get_product_details": _get_product_details,
        "check_stock": _check_stock,
        "add_to_cart": _add_to_cart,
        "check_cod_eligibility": _check_cod_eligibility,
        "check_active_promotions": _check_active_promotions,
        "apply_discount": _apply_discount,
        "create_order": _create_order,
        "create_payment_link": _create_payment_link,
        "track_order": _track_order,
        "escalate_to_human": _escalate_to_human,
    }

    handler = handlers.get(tool_name)
    if not handler:
        return {"error": f"Unknown tool: {tool_name}"}

    try:
        # Inject ctx for tools that need session state
        if tool_name in ("add_to_cart", "apply_discount", "create_order"):
            return handler(**arguments, _ctx=ctx)
        return handler(**arguments)
    except Exception as e:
        logger.error("tool_execution_error", tool=tool_name, error=str(e))
        return {"error": str(e)}


def _search_products(query: str = None, category: str = None,
                     min_price: float = None, max_price: float = None) -> dict:
    filters = {}
    if category:
        filters["category"] = category
    if min_price is not None:
        filters["min_price"] = min_price
    if max_price is not None:
        filters["max_price"] = max_price

    result = product_repo.find_all(
        page=1, per_page=5, filters=filters, search=query
    )
    products = []
    for p in result["items"]:
        products.append({
            "id": p["id"],
            "name": p["name"],
            "price": float(p["price"]),
            "currency": p.get("currency_code", "INR"),
            "in_stock": p.get("stock_quantity", 0) > 0,
            "image": p.get("primary_image"),
        })
    return {"products": products, "total": result["total"]}


def _get_product_details(product_id: str = None, slug: str = None) -> dict:
    if slug:
        product = product_repo.find_by_slug(slug)
    elif product_id:
        product = product_repo.find_by_id(product_id)
    else:
        return {"error": "Provide product_id or slug."}

    if not product:
        return {"error": "Product not found."}

    return {
        "id": product["id"],
        "name": product["name"],
        "description": product.get("description", ""),
        "price": float(product["price"]),
        "currency": product.get("currency_code", "INR"),
        "stock": product.get("stock_quantity", 0),
        "images": product.get("images", []),
        "variants": product.get("variants", []),
        "dimensions": product.get("dimensions"),
        "material": product.get("material"),
    }


def _check_stock(product_id: str) -> dict:
    product = product_repo.find_by_id(product_id)
    if not product:
        return {"error": "Product not found."}
    qty = product.get("stock_quantity", 0)
    return {
        "product_id": product_id,
        "in_stock": qty > 0,
        "quantity": qty,
        "low_stock": 0 < qty <= 5,
    }


def _create_payment_link(order_id: str) -> dict:
    link_data = payment_service.create_payment_link(order_id, channel="social")
    return {
        "payment_url": link_data.get("payment_url"),
        "expires_at": link_data.get("expires_at"),
    }


def _track_order(order_number: str) -> dict:
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, order_number, status, payment_status, total_amount,
                   tracking_number, carrier, shipped_at, delivered_at
            FROM orders WHERE order_number = ?
            """,
            (order_number,),
        )
        row = cursor.fetchone()
        if not row:
            return {"error": "Order not found."}
        columns = [desc[0] for desc in cursor.description]
        order = dict(zip(columns, row))
        return {
            "order_number": order["order_number"],
            "status": order["status"],
            "payment_status": order["payment_status"],
            "total": float(order["total_amount"]),
            "tracking": order.get("tracking_number"),
            "carrier": order.get("carrier"),
        }


def _escalate_to_human(reason: str, priority: str = "normal") -> dict:
    return {
        "escalated": True,
        "message": "Connecting you with a human support agent. Please wait...",
        "reason": reason,
        "priority": priority,
    }


# ──────────────────────────────────────────────
# New tools: Cart, COD, Discounts, Order creation
# ──────────────────────────────────────────────

def _add_to_cart(product_id: str, variant: str = None, qty: int = 1,
                 _ctx=None) -> dict:
    """Add item to the conversation-scoped cart."""
    product = product_repo.find_by_id(product_id)
    if not product:
        return {"error": "Product not found."}

    stock = product.get("stock_quantity", 0)
    if stock <= 0:
        return {"error": f"{product['name']} is currently out of stock.",
                "in_stock": False}

    if qty > stock:
        return {"error": f"Only {stock} units available.", "available": stock}

    price = float(product["price"])
    # Apply variant price adjustment
    if variant and product.get("variants"):
        for v in product["variants"]:
            if (v.get("value", "").lower() == variant.lower()
                    or v.get("label", "").lower() == variant.lower()):
                price += v.get("price_adjustment", 0)
                break

    item = {
        "product_id": product_id,
        "name": product["name"],
        "variant": variant,
        "qty": qty,
        "unit_price": price,
        "line_total": price * qty,
        "currency": product.get("currency_code", "INR"),
    }

    # Persist to session context if available
    if _ctx is not None:
        _ctx.cart_items.append(item)
        _ctx.current_product_id = product_id

    return {
        "added": True,
        "item": item,
        "cart_count": len(_ctx.cart_items) if _ctx else 1,
    }


def _check_cod_eligibility(country: str, order_total: float,
                           currency: str = "INR") -> dict:
    """Check COD eligibility using rules from conversation_flows."""
    from social_agent.conversation_flows import CODEligibility
    result = CODEligibility.check(
        country_code=country, order_total=order_total, currency=currency,
    )
    return {
        "eligible": result.eligible,
        "reason": result.reason,
        "fee": result.fee,
        "currency": result.currency,
    }


def _check_active_promotions() -> dict:
    """Look up currently active discount codes."""
    try:
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT code, description, discount_type, discount_value,
                       min_order_amount, max_uses, use_count, ends_at
                FROM discount_codes
                WHERE is_active = 1
                  AND (starts_at IS NULL OR starts_at <= GETUTCDATE())
                  AND (ends_at IS NULL OR ends_at >= GETUTCDATE())
                  AND (max_uses IS NULL OR use_count < max_uses)
                ORDER BY created_at DESC
                """,
            )
            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

            if not rows:
                return {"has_active": False, "promotions": []}

            promos = []
            for r in rows:
                promos.append({
                    "code": r["code"],
                    "description": r.get("description", ""),
                    "type": r["discount_type"],
                    "value": float(r["discount_value"]),
                    "min_order": float(r["min_order_amount"]) if r.get("min_order_amount") else None,
                })
            return {
                "has_active": True,
                "promotions": promos,
                # Surface the best one for the agent
                "code": promos[0]["code"],
                "description": promos[0]["description"],
                "type": promos[0]["type"],
                "value": promos[0]["value"],
            }
    except Exception as e:
        logger.error("check_promotions_error", error=str(e))
        return {"has_active": False, "promotions": [], "error": str(e)}


def _apply_discount(code: str, _ctx=None) -> dict:
    """Validate and apply a discount code to the current cart."""
    try:
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, discount_type, discount_value, min_order_amount,
                       max_uses, use_count, scope, ends_at
                FROM discount_codes
                WHERE code = ? AND is_active = 1
                  AND (starts_at IS NULL OR starts_at <= GETUTCDATE())
                  AND (ends_at IS NULL OR ends_at >= GETUTCDATE())
                """,
                (code.upper(),),
            )
            row = cursor.fetchone()
            if not row:
                return {"applied": False, "error": "Invalid or expired discount code."}

            columns = [desc[0] for desc in cursor.description]
            disc = dict(zip(columns, row))

        # Check max uses
        if disc.get("max_uses") and disc["use_count"] >= disc["max_uses"]:
            return {"applied": False, "error": "This discount code has been fully redeemed."}

        # Calculate cart subtotal
        cart_items = _ctx.cart_items if _ctx else []
        subtotal = sum(item.get("line_total", 0) for item in cart_items)

        if subtotal <= 0:
            return {"applied": False, "error": "Your cart is empty."}

        # Min order check
        min_order = float(disc["min_order_amount"]) if disc.get("min_order_amount") else 0
        if subtotal < min_order:
            return {
                "applied": False,
                "error": f"Minimum order of ₹{min_order:,.0f} required for this code.",
            }

        # Calculate discount
        disc_type = disc["discount_type"]
        disc_value = float(disc["discount_value"])

        if disc_type == "percentage":
            discount_amount = round(subtotal * disc_value / 100, 2)
        elif disc_type == "fixed_amount":
            discount_amount = min(disc_value, subtotal)
        elif disc_type == "free_shipping":
            discount_amount = 0  # handled separately
        else:
            discount_amount = 0

        new_total = max(subtotal - discount_amount, 0)

        # Store on context
        if _ctx:
            _ctx.metadata["discount_code"] = code.upper()
            _ctx.metadata["discount_amount"] = discount_amount

        return {
            "applied": True,
            "code": code.upper(),
            "discount_type": disc_type,
            "discount_amount": discount_amount,
            "subtotal": subtotal,
            "new_total": new_total,
            "currency": "INR",
        }
    except Exception as e:
        logger.error("apply_discount_error", error=str(e))
        return {"applied": False, "error": str(e)}


def _create_order(payment_method: str, gateway: str,
                  address: str = None, _ctx=None) -> dict:
    """Create a draft order from the session cart."""
    if not _ctx or not _ctx.cart_items:
        return {"error": "Cart is empty. Add items before placing an order."}

    subtotal = sum(item.get("line_total", 0) for item in _ctx.cart_items)
    discount = _ctx.metadata.get("discount_amount", 0)
    currency = _ctx.cart_items[0].get("currency", "INR")

    # Shipping
    from social_agent.conversation_flows import (
        FREE_SHIPPING_THRESHOLD_INR, DEFAULT_SHIPPING_INR, COD_FEE_INR,
    )
    shipping = 0 if subtotal >= FREE_SHIPPING_THRESHOLD_INR else DEFAULT_SHIPPING_INR
    cod_fee = COD_FEE_INR if payment_method == "cod" else 0
    total = subtotal - discount + shipping + cod_fee

    try:
        from datetime import datetime
        order_number = f"MIW-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"

        with TransactionManager() as txn:
            cursor = txn.cursor()
            order_id = str(uuid.uuid4())
            payment_status = "cod_pending" if payment_method == "cod" else "pending"

            cursor.execute(
                """
                INSERT INTO orders
                    (id, order_number, customer_id, channel, status,
                     payment_status, payment_method, payment_gateway,
                     subtotal, discount_amount, shipping_amount, tax_amount,
                     total_amount, currency_code, shipping_address,
                     created_at, updated_at)
                VALUES (?, ?, ?, ?, 'pending',
                        ?, ?, ?,
                        ?, ?, ?, 0,
                        ?, ?, ?,
                        GETUTCDATE(), GETUTCDATE())
                """,
                (
                    order_id, order_number,
                    _ctx.customer_id, _ctx.channel,
                    payment_status, payment_method, gateway,
                    subtotal, discount, shipping,
                    total, currency, address or "",
                ),
            )

            # Insert line items
            for item in _ctx.cart_items:
                cursor.execute(
                    """
                    INSERT INTO order_items
                        (id, order_id, product_id, variant_info,
                         quantity, unit_price, line_total, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, GETUTCDATE())
                    """,
                    (
                        str(uuid.uuid4()), order_id,
                        item["product_id"],
                        item.get("variant", ""),
                        item["qty"],
                        item["unit_price"],
                        item["line_total"],
                    ),
                )

            txn.commit()

        # Update context
        _ctx.order_id = order_id
        _ctx.metadata["order_number"] = order_number

        return {
            "order_id": order_id,
            "order_number": order_number,
            "status": "pending",
            "payment_status": payment_status,
            "subtotal": subtotal,
            "discount": discount,
            "shipping": shipping,
            "cod_fee": cod_fee,
            "total": total,
            "currency": currency,
            "items_count": len(_ctx.cart_items),
        }
    except Exception as e:
        logger.error("create_order_error", error=str(e))
        return {"error": f"Failed to create order: {str(e)}"}
