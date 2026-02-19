"""
MakeinWood — Page Routes (View Layer)
Serves Jinja2 templates for storefront and admin pages.
"""
from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


# ──────────────────────────────────────────────
# Storefront pages
# ──────────────────────────────────────────────

@pages_bp.route("/")
def home():
    return render_template("storefront/home.html")


@pages_bp.route("/shop")
def shop():
    return render_template("storefront/shop.html")


@pages_bp.route("/product/<slug>")
def product_detail(slug):
    return render_template("storefront/product_detail.html", product={"slug": slug})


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
    return render_template("storefront/account.html")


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
    return render_template("auth/login.html")


# ──────────────────────────────────────────────
# Admin pages
# ──────────────────────────────────────────────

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
