"""
MakeinWood — AI Module
Product description enrichment, customer insights, analytics summaries,
and AI-powered support assistant.
"""
import json
import structlog
from flask import Blueprint, request, g, current_app
from openai import OpenAI
from common.transaction import TransactionManager, ReadOnlyConnection
from common.responses import success_response
from common.exceptions import ValidationError
from common.audit import audit_log
from auth.decorators import require_permissions, require_auth

logger = structlog.get_logger(__name__)


class AIService:
    """Centralised AI capabilities using OpenAI GPT-4o."""

    def _client(self):
        return OpenAI(api_key=current_app.config.get("OPENAI_API_KEY"))

    def _model(self):
        return current_app.config.get("OPENAI_MODEL", "gpt-4o")

    # ── Product Description Enrichment ──

    def enrich_product(self, product: dict) -> dict:
        """Generate SEO-optimised product description, features, and tags."""
        prompt = f"""You are a product copywriter for MakeinWood, a premium handcrafted wood products brand.

Product: {product.get('name', '')}
Category: {product.get('category', '')}
Material: {product.get('material', '')}
Dimensions: {product.get('dimensions', '')}
Current Description: {product.get('description', '')}

Generate:
1. A compelling product description (150–200 words) emphasising craftsmanship and materials
2. 5–7 bullet-point key features
3. 5 SEO tags/keywords
4. A meta description (155 chars max)

Return JSON with keys: description, features (array), tags (array), meta_description"""

        resp = self._client().chat.completions.create(
            model=self._model(),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.7,
            max_tokens=800,
        )
        return json.loads(resp.choices[0].message.content)

    # ── Analytics Insight Generation ──

    def generate_insights(self, analytics_data: dict) -> dict:
        """Generate actionable business insights from analytics data."""
        prompt = f"""You are a business analyst for MakeinWood, a handcrafted wood products ecommerce store.

Analyse this data and provide 3–5 actionable insights:
{json.dumps(analytics_data, default=str)}

For each insight, provide:
- title: Brief heading
- observation: What the data shows
- recommendation: Specific action to take
- priority: high/medium/low

Return JSON with key "insights" containing an array."""

        resp = self._client().chat.completions.create(
            model=self._model(),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.5,
            max_tokens=1000,
        )
        return json.loads(resp.choices[0].message.content)

    # ── Support Assistant ──

    def support_assist(self, query: str, order_context: dict = None) -> str:
        """Help support staff draft a response to a customer inquiry."""
        system = """You are a support assistant for MakeinWood staff. 
Help draft professional, empathetic responses to customer inquiries.
- Be concise and solution-oriented
- Reference order details if provided
- Follow MakeinWood's return/refund policy: 7-day returns, 15-day exchanges
- Do not make promises outside policy"""

        messages = [{"role": "system", "content": system}]
        if order_context:
            messages.append({
                "role": "system",
                "content": f"Order context: {json.dumps(order_context, default=str)}",
            })
        messages.append({"role": "user", "content": query})

        resp = self._client().chat.completions.create(
            model=self._model(),
            messages=messages,
            temperature=0.6,
            max_tokens=500,
        )
        return resp.choices[0].message.content

    # ── Content Generation ──

    def generate_blog_outline(self, topic: str) -> dict:
        """Generate a blog post outline about woodworking or products."""
        prompt = f"""Create a blog post outline for MakeinWood about: {topic}

Include:
- title: SEO-friendly title
- meta_description: 155 chars
- sections: array of {{heading, key_points[]}}  (4–6 sections)
- target_keywords: array of 5 keywords

Return as JSON."""

        resp = self._client().chat.completions.create(
            model=self._model(),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.7,
            max_tokens=800,
        )
        return json.loads(resp.choices[0].message.content)


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

ai_bp = Blueprint("ai", __name__, url_prefix="/api/v1/admin/ai")
ai_service = AIService()


@ai_bp.route("/enrich-product", methods=["POST"])
@require_permissions("products.edit")
def enrich_product():
    """AI-enrich a product's description and metadata."""
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")

    if product_id:
        # Load product from DB
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
            columns = [desc[0] for desc in cursor.description]
            row = cursor.fetchone()
            if not row:
                raise ValidationError("Product not found.")
            product = dict(zip(columns, row))
    else:
        product = data

    result = ai_service.enrich_product(product)

    # Optionally auto-apply to product
    if (data.get("apply") or data.get("auto_apply")) and product_id:
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                """
                UPDATE products SET description = ?, meta_description = ?,
                       tags = ?, updated_at = GETUTCDATE() WHERE id = ?
                """,
                (
                    result.get("description", ""),
                    result.get("meta_description", ""),
                    json.dumps(result.get("tags", [])),
                    product_id,
                ),
            )
            txn.commit()
        audit_log("product.ai_enriched", resource_type="product", resource_id=product_id,
                  actor_id=g.current_user_id)

    return success_response(data=result)


@ai_bp.route("/insights", methods=["POST"])
@require_permissions("analytics.view")
def generate_insights():
    """Generate AI insights from analytics data."""
    data = request.get_json(silent=True) or {}
    result = ai_service.generate_insights(data)
    return success_response(data=result)


@ai_bp.route("/support-assist", methods=["POST"])
@require_permissions("orders.view")
def support_assist():
    """AI draft response for support staff."""
    data = request.get_json(silent=True) or {}
    query = data.get("query", "")
    order_context = data.get("order_context")
    if not query:
        raise ValidationError("Query is required.")
    response = ai_service.support_assist(query, order_context)
    return success_response(data={"draft_response": response})


@ai_bp.route("/blog-outline", methods=["POST"])
@require_permissions("content.create")
def blog_outline():
    """Generate a blog post outline."""
    data = request.get_json(silent=True) or {}
    topic = data.get("topic", "")
    if not topic:
        raise ValidationError("Topic is required.")
    result = ai_service.generate_blog_outline(topic)
    return success_response(data=result)
