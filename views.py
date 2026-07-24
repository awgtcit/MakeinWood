"""
MakeinWood — Page Routes (View Layer)
Serves Jinja2 templates for storefront and admin pages.
"""
from flask import Blueprint, render_template, redirect, Response, current_app

pages_bp = Blueprint("pages", __name__)


def _site_base() -> str:
    return (current_app.config.get("APP_URL") or "http://localhost:5000").rstrip("/")


# ──────────────────────────────────────────────
# Storefront pages
# ──────────────────────────────────────────────

@pages_bp.route("/")
def home():
    return render_template("storefront/home.html")


@pages_bp.route("/shop")
def shop():
    return render_template("storefront/shop.html")


@pages_bp.route("/partials/product-modal")
def product_modal_partial():
    return render_template("admin/partials/product_modal.html")


@pages_bp.route("/product/<slug>")
def product_detail(slug):
    # Server-render product data so crawlers/AI bots get real title, meta
    # tags, and JSON-LD (page JS still hydrates the interactive parts).
    product = {"slug": slug}
    try:
        from products.repository import ProductRepository
        found = ProductRepository().find_by_slug(slug)
        if found and found.get("status") == "active":
            product = found
    except Exception:
        pass  # DB unavailable — fall back to the JS-rendered shell
    return render_template("storefront/product_detail.html", product=product)


@pages_bp.route("/services")
def services():
    return render_template("storefront/services.html")


@pages_bp.route("/about")
def about():
    return render_template("storefront/about.html")


@pages_bp.route("/contact")
def contact():
    return render_template("storefront/contact.html")


@pages_bp.route("/cart")
def cart():
    return render_template("storefront/cart.html")


@pages_bp.route("/account")
def account():
    # Account page moved to /login (same state-based template handles profile too).
    return redirect("/login")


@pages_bp.route("/page/faq")
def faq_page():
    return render_template("storefront/faq.html")

@pages_bp.route("/page/<slug>")
def cms_page(slug):
    if slug == "faq":
        # Defensive: redirect to the dedicated FAQ route if hit
        return render_template("storefront/faq.html")
    return render_template("storefront/cms_page.html", slug=slug)


# ──────────────────────────────────────────────
# Auth pages
# ──────────────────────────────────────────────

@pages_bp.route("/login")
def login():
    # Customer login / register (also serves the logged-in profile view).
    return render_template("storefront/account.html")


# ──────────────────────────────────────────────
# Admin pages
# ──────────────────────────────────────────────

@pages_bp.route("/admin/login")
def admin_login():
    # Admin/staff login — email + password only, no social sign-in.
    return render_template("auth/login.html")


@pages_bp.route("/admin")
def admin_dashboard():
    return render_template("admin/dashboard.html")


@pages_bp.route("/admin/orders")
def admin_orders():
    return render_template("admin/orders.html")


@pages_bp.route("/admin/products")
def admin_products():
    return render_template("admin/products.html")


@pages_bp.route("/admin/customers")
def admin_customers():
    return render_template("admin/customers.html")


@pages_bp.route("/admin/bookings")
def admin_bookings():
    return render_template("admin/bookings.html")


@pages_bp.route("/admin/analytics")
def admin_analytics():
    return render_template("admin/analytics.html")


@pages_bp.route("/admin/settings")
def admin_settings():
    return render_template("admin/settings.html")


@pages_bp.route("/admin/social-agent")
def admin_social_agent():
    return render_template("admin/social_agent.html")


@pages_bp.route("/admin/cms")
def admin_cms():
    return render_template("admin/cms.html")


@pages_bp.route("/admin/ai-tools")
def admin_ai_tools():
    return render_template("admin/ai_tools.html")


@pages_bp.route("/admin/theme")
def admin_theme():
    return render_template("admin/theme.html")


@pages_bp.route("/admin/page-editor")
def admin_page_editor():
    return render_template("admin/page_editor.html")


@pages_bp.route("/admin/rules")
def admin_rules():
    return render_template("admin/rules.html")


@pages_bp.route("/admin/roles")
def admin_roles():
    return render_template("admin/roles.html")


@pages_bp.route("/admin/staff")
def admin_staff():
    return render_template("admin/staff.html")


@pages_bp.route("/admin/audit-log")
def admin_audit_log():
    return render_template("admin/audit_log.html")


# ──────────────────────────────────────────────
# SEO / GEO endpoints
# ──────────────────────────────────────────────

@pages_bp.route("/favicon.ico")
def favicon():
    # Browsers and crawlers request /favicon.ico at the root by convention.
    from flask import send_from_directory
    return send_from_directory(current_app.static_folder, "favicon.ico")


_INDEXABLE_PAGES = ["/", "/shop", "/services", "/about", "/contact", "/page/faq"]


def _active_product_rows():
    """[(slug, updated_at), ...] for active products; empty list if DB is down."""
    try:
        from common.transaction import ReadOnlyConnection
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT slug, updated_at FROM products WHERE status = 'active'")
            return cursor.fetchall()
    except Exception:
        return []


@pages_bp.route("/robots.txt")
def robots_txt():
    body = "\n".join([
        "User-agent: *",
        "Disallow: /admin",
        "Disallow: /api/",
        "Disallow: /cart",
        "Disallow: /account",
        "Disallow: /login",
        "Disallow: /partials/",
        "Disallow: /setup",
        "Allow: /",
        "",
        f"Sitemap: {_site_base()}/sitemap.xml",
        "",
    ])
    return Response(body, mimetype="text/plain")


@pages_bp.route("/sitemap.xml")
def sitemap_xml():
    from xml.sax.saxutils import escape
    base = _site_base()
    entries = []
    for path in _INDEXABLE_PAGES:
        entries.append(f"<url><loc>{escape(base + path)}</loc></url>")
    for slug, updated_at in _active_product_rows():
        lastmod = f"<lastmod>{str(updated_at)[:10]}</lastmod>" if updated_at else ""
        entries.append(f"<url><loc>{escape(base + '/product/' + slug)}</loc>{lastmod}</url>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(entries) + "</urlset>"
    )
    return Response(xml, mimetype="application/xml")


# ── Markdown for Agents: Accept: text/markdown → markdown view of the page ──

_STATIC_MD_PAGES = {
    "/services": (
        "# Woodworking Services — MakeinWood\n\n"
        "Professional services, bookable via https://makeinwood.online/services:\n\n"
        "- **CNC routing** — precision-cut panels, signage and decorative work\n"
        "- **Custom furniture design** — made-to-order tables, beds, wardrobes\n"
        "- **Wood restoration** — repair and refinishing of existing pieces\n"
        "- **Carpentry consultation** — project planning with our artisans\n"
    ),
    "/about": (
        "# About MakeinWood\n\n"
        "MakeinWood is an Indian brand for premium handcrafted wood products: "
        "custom furniture, home decor, wall art, and bespoke CNC woodworking. "
        "Every piece is made to order by skilled artisans.\n"
    ),
    "/contact": (
        "# Contact MakeinWood\n\n"
        "- Email: hello@makeinwood.com\n"
        "- WhatsApp: +91 75102 02425\n"
        "- Instagram: @makeinwoodofficial\n"
        "- Contact form: https://makeinwood.online/contact\n"
    ),
}


def _markdown_page(path: str):
    """Markdown rendition of a storefront page, or None to fall through to HTML."""
    base = _site_base()
    if path == "/":
        lines = [
            "# MakeinWood — Premium Handcrafted Wood Products",
            "",
            "Custom furniture, home decor, wall art and bespoke CNC woodworking, "
            "made to order in India. Prices in INR.",
            "",
            f"- [Shop]({base}/shop) · [Services]({base}/services) · "
            f"[About]({base}/about) · [Contact]({base}/contact)",
            f"- Public API: {base}/docs/api",
            "",
        ]
        return "\n".join(lines)
    if path == "/shop":
        lines = ["# Shop — MakeinWood", ""]
        try:
            from common.transaction import ReadOnlyConnection
            with ReadOnlyConnection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name, slug, base_price, currency FROM products WHERE status = 'active' ORDER BY name"
                )
                for name, slug, price, currency in cursor.fetchall():
                    lines.append(f"- [{name}]({base}/product/{slug}) — {currency or 'INR'} {price}")
        except Exception:
            lines.append(f"Product list unavailable — see {base}/api/v1/products")
        lines.append("")
        return "\n".join(lines)
    if path.startswith("/product/"):
        slug = path[len("/product/"):]
        try:
            from products.repository import ProductRepository
            p = ProductRepository().find_by_slug(slug)
        except Exception:
            p = None
        if not p or p.get("status") != "active":
            return None
        stock = "In stock" if (not p.get("track_inventory") or (p.get("stock_quantity") or 0) > 0) else "Out of stock"
        return (
            f"# {p['name']} — MakeinWood\n\n"
            f"**Price:** {p.get('currency') or 'INR'} {p.get('base_price')}  \n"
            f"**Availability:** {stock}  \n"
            f"**URL:** {base}/product/{p['slug']}\n\n"
            f"{p.get('seo_description') or p.get('description') or ''}\n"
        )
    return _STATIC_MD_PAGES.get(path)


@pages_bp.before_app_request
def _markdown_for_agents():
    from flask import request
    if request.method != "GET" or "text/markdown" not in request.headers.get("Accept", ""):
        return None
    md = _markdown_page(request.path)
    if md is not None:
        return Response(md, mimetype="text/markdown")
    return None


# ── Agent Skills discovery (agentskills.io RFC v0.2.0) ──

_SHOPPING_SKILL_MD = """---
name: shopping-makeinwood
description: Browse and search the MakeinWood catalog of handcrafted wood products via the public JSON API.
---

# Shopping at MakeinWood

MakeinWood sells handcrafted wood furniture, decor and CNC creations (prices in INR).

## Browse products

`GET https://makeinwood.online/api/v1/products?search=<query>&per_page=10`

Response: `{"success": true, "data": {"items": [{"name", "slug", "base_price", ...}]}}`

## Product details

`GET https://makeinwood.online/api/v1/products/<slug>` — full details with images,
variants and stock. Human page: `https://makeinwood.online/product/<slug>`
(request it with `Accept: text/markdown` for a markdown version).

## Notes

- No authentication needed for browsing. Rate limit: 200 req/min.
- Checkout and custom orders happen on the website or via WhatsApp +91 75102 02425.
"""


@pages_bp.route("/.well-known/agent-skills/shopping-makeinwood/SKILL.md")
def agent_skill_shopping():
    return Response(_SHOPPING_SKILL_MD, mimetype="text/markdown")


@pages_bp.route("/.well-known/agent-skills/index.json")
def agent_skills_index():
    import json
    import hashlib
    digest = hashlib.sha256(_SHOPPING_SKILL_MD.encode("utf-8")).hexdigest()
    index = {
        "$schema": "https://schemas.agentskills.io/discovery/0.2.0/schema.json",
        "skills": [
            {
                "name": "shopping-makeinwood",
                "type": "skill-md",
                "description": "Browse and search the MakeinWood catalog of handcrafted wood products via the public JSON API.",
                "url": f"{_site_base()}/.well-known/agent-skills/shopping-makeinwood/SKILL.md",
                "digest": f"sha256:{digest}",
            }
        ],
    }
    return Response(json.dumps(index), mimetype="application/json")


@pages_bp.route("/.well-known/api-catalog")
def api_catalog():
    # RFC 9727 — machine-readable catalog of this site's public API.
    import json
    base = _site_base()
    linkset = {
        "linkset": [
            {
                "anchor": f"{base}/api/v1",
                "service-doc": [{"href": f"{base}/docs/api", "type": "text/markdown"}],
                "status": [{"href": f"{base}/health"}],
            }
        ]
    }
    return Response(json.dumps(linkset), mimetype="application/linkset+json")


@pages_bp.route("/docs/api")
def api_docs():
    # Public API surface only — the full internal spec (admin endpoints,
    # DB schema) intentionally stays out of public docs.
    base = _site_base()
    doc = f"""# MakeinWood Public API

Base URL: `{base}/api/v1`

All responses are JSON: `{{"success": bool, "data": ..., "message": str}}`.
No authentication is required for the endpoints below. Rate limit: 200 req/min.

## Products
- `GET /products` — list products. Query params: `search`, `page`, `per_page`,
  `category`, `sort` (name|price), `order` (asc|desc).
- `GET /products/<id-or-slug>` — single product with images, variants, categories.

## Content
- `GET /cms/banners` — active promotional banners.
- `GET /page-content/<page>` — published page content blocks.

## Newsletter
- `POST /notifications/subscribe` — body `{{"email": "you@example.com"}}`.

## Health
- `GET {base}/health` — service status.

## Discovery
- Sitemap: {base}/sitemap.xml
- Site summary for agents: {base}/llms.txt
"""
    return Response(doc, mimetype="text/markdown")


@pages_bp.route("/llms.txt")
def llms_txt():
    # GEO: plain-text site summary for AI crawlers (ChatGPT, Claude, Perplexity, etc.)
    base = _site_base()
    lines = [
        "# MakeinWood",
        "",
        "> MakeinWood is an Indian brand for premium handcrafted wood products: "
        "custom furniture, home decor, wall art, and bespoke CNC routing and "
        "woodworking services. Every piece is made to order by skilled artisans.",
        "",
        "## Key pages",
        f"- [Shop all products]({base}/shop): full catalog with prices in INR",
        f"- [Woodworking services]({base}/services): CNC routing, custom furniture design, wood restoration, carpentry consultation",
        f"- [About]({base}/about): the brand story and artisans",
        f"- [Contact]({base}/contact): custom orders and wholesale enquiries",
        f"- [FAQ]({base}/page/faq): shipping, returns, custom order process",
        "",
        "## Products",
    ]
    for slug, _ in _active_product_rows()[:100]:
        lines.append(f"- {base}/product/{slug}")
    lines.append("")
    return Response("\n".join(lines), mimetype="text/plain")
