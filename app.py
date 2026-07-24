"""
MakeinWood — Flask Application Factory

Dual-mode boot:
  • Setup mode  — first run (no instance/config.json or setup_complete=false).
                  Only serves the setup wizard; no DB pool, no API blueprints.
  • Normal mode — fully configured. Loads DB pool, all 25 blueprints, CORS,
                  rate limiter, error handlers, etc.
"""
import os
import json
import structlog
from flask import Flask, jsonify, redirect, request, url_for
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import config_by_name, is_setup_complete
from common.database import init_db
from common.observability import setup_logging, request_id_middleware
from common.exceptions import MakeInWoodError
from common.responses import error_response

logger = structlog.get_logger(__name__)


def create_app(config_name: str = None) -> Flask:
    """
    Application factory.

    Usage:
        app = create_app("development")
        app = create_app("production")
    """
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_by_name[config_name])

    # Ensure a secret key exists (needed for session/flash even in setup mode)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = "setup-temp-secret-change-me"

    # ── Logging (always) ──
    setup_logging(app)

    # ── Decide boot mode ──
    if not is_setup_complete():
        _boot_setup_mode(app, config_name)
    else:
        _boot_normal_mode(app, config_name)

    @app.after_request
    def _no_store_html(response):
        # HTML pages embed inline JS/CSS; without this, browsers cache stale
        # markup and run outdated scripts after a deploy. Static assets and JSON
        # keep their own caching (only text/html is forced fresh).
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            # RFC 8288 Link headers — agent/crawler discovery of machine-readable resources
            response.headers["Link"] = ", ".join([
                '</.well-known/api-catalog>; rel="api-catalog"',
                '</docs/api>; rel="service-doc"; type="text/markdown"',
                '</llms.txt>; rel="alternate"; type="text/markdown"',
            ])
        return response

    return app


# ─────────────────────────────────────────────
# Setup mode — first-run wizard only
# ─────────────────────────────────────────────
def _boot_setup_mode(app: Flask, config_name: str):
    """Minimal boot: only serves /setup wizard + static assets."""

    from setup.controllers import setup_bp
    app.register_blueprint(setup_bp)

    # Redirect every non-setup URL to the wizard
    @app.before_request
    def _redirect_to_setup():
        # If setup was completed after this process started, stop redirecting
        if is_setup_complete():
            return None
        allowed_prefixes = ("/setup", "/static", "/health")
        if not request.path.startswith(allowed_prefixes):
            return redirect(url_for("setup.welcome"))

    # Health check (always available)
    @app.route("/health", methods=["GET"])
    def health_check():
        return jsonify({"status": "setup_required", "service": "MakeinWood API"}), 200

    # Minimal error handlers
    _register_error_handlers(app)

    logger.info("app_created", config=config_name, mode="setup")


# ─────────────────────────────────────────────
# Normal mode — full application
# ─────────────────────────────────────────────
def _boot_normal_mode(app: Flask, config_name: str):
    """Full boot: database pool, all blueprints, CORS, rate limiter."""

    # ── Database ──
    init_db(app)

    # ── CORS ──
    CORS(app, resources={
        r"/api/*": {
            "origins": app.config.get("CORS_ORIGINS", "*").split(","),
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Request-ID", "X-Idempotency-Key"],
            "expose_headers": ["X-Request-ID"],
        }
    })

    # ── Rate Limiting ──
    # Use memory:// if Redis is not available
    _redis_url = app.config.get("REDIS_URL", "memory://")
    if _redis_url.startswith("redis://") or _redis_url.startswith("rediss://"):
        try:
            import redis as _redis_check
            _r = _redis_check.from_url(_redis_url, socket_connect_timeout=1)
            _r.ping()
            _storage_uri = _redis_url
        except Exception:
            logger.warning("redis_unavailable_falling_back_to_memory", url=_redis_url)
            _storage_uri = "memory://"
    else:
        _storage_uri = _redis_url

    limiter = Limiter(
        key_func=get_remote_address,
        app=app,
        default_limits=["200 per minute"],
        storage_uri=_storage_uri,
    )
    app.limiter = limiter

    # ── Request middleware ──
    request_id_middleware(app)

    # ── Register blueprints ──
    _register_blueprints(app)

    # ── Error handlers ──
    _register_error_handlers(app)

    # ── Health check ──
    @app.route("/health", methods=["GET"])
    def health_check():
        return jsonify({"status": "healthy", "service": "MakeinWood API"}), 200

    # ── Hero image context processor ──
    @app.context_processor
    def inject_hero_images():
        """Inject hero image URLs and shop promo text settings for storefront pages."""
        try:
            from common.transaction import ReadOnlyConnection
            with ReadOnlyConnection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT setting_key, setting_value FROM store_settings "
                    "WHERE (setting_key LIKE 'hero_bg_%' AND setting_value IS NOT NULL AND setting_value != '') "
                    "OR setting_key IN ("
                    "'shop_promo_title_template', 'shop_promo_subtitle_template', "
                    "'shop_offer_title_template', 'shop_offer_subtitle_template', "
                    "'shop_offer_button_label', 'shop_offer_badges_csv', "
                    "'shop_deal_title_template', 'shop_deal_subtitle', 'shop_deal_cta_label', "
                    "'shop_offer_cards_json'"
                    ")"
                )
                rows = cursor.fetchall()

            hero_images = {
                row[0][len("hero_bg_"):]: row[1]
                for row in rows
                if isinstance(row[0], str) and row[0].startswith("hero_bg_") and row[1]
            }

            shop_promo_settings = {
                "title_template": "{category} Collection",
                "subtitle_template": "Premium handcrafted pieces in this category",
            }

            shop_offer_settings = {
                "title_template": "{name} Offer",
                "subtitle_template": "Explore our collection",
                "button_label": "Click to More",
                "badges_csv": "New Arrivals,Trending,Best Seller",
                "deal_title_template": "{name} - Up to {discount}% Off",
                "deal_subtitle": "Handcrafted to order, limited availability",
                "deal_cta_label": "Shop the Deal ->",
                "cards": [
                    {
                        "title": "Custom Furniture Offer",
                        "subtitle": "Tables, shelves & wardrobes",
                        "badge": "New Arrivals",
                        "button_label": "Click to More",
                        "bg_image_url": "",
                        "product_ids": [],
                        "discount_percent": 15,
                        "start_at": "",
                        "end_at": "",
                        "is_active": False,
                        "status": "inactive",
                        "created_by": "",
                        "created_at": "",
                        "updated_by": "",
                        "updated_at": "",
                    },
                    {
                        "title": "Home Decor Offer",
                        "subtitle": "Wall art, clocks & accents",
                        "badge": "Trending",
                        "button_label": "Click to More",
                        "bg_image_url": "",
                        "product_ids": [],
                        "discount_percent": 20,
                        "start_at": "",
                        "end_at": "",
                        "is_active": False,
                        "status": "inactive",
                        "created_by": "",
                        "created_at": "",
                        "updated_by": "",
                        "updated_at": "",
                    },
                    {
                        "title": "CNC Creations Offer",
                        "subtitle": "Precision-routed designs",
                        "badge": "Best Seller",
                        "button_label": "Click to More",
                        "bg_image_url": "",
                        "product_ids": [],
                        "discount_percent": 25,
                        "start_at": "",
                        "end_at": "",
                        "is_active": False,
                        "status": "inactive",
                        "created_by": "",
                        "created_at": "",
                        "updated_by": "",
                        "updated_at": "",
                    },
                ],
            }

            for key, value in rows:
                if key == "shop_promo_title_template" and value:
                    shop_promo_settings["title_template"] = value
                elif key == "shop_promo_subtitle_template" and value:
                    shop_promo_settings["subtitle_template"] = value
                elif key == "shop_offer_title_template" and value:
                    shop_offer_settings["title_template"] = value
                elif key == "shop_offer_subtitle_template" and value:
                    shop_offer_settings["subtitle_template"] = value
                elif key == "shop_offer_button_label" and value:
                    shop_offer_settings["button_label"] = value
                elif key == "shop_offer_badges_csv" and value:
                    shop_offer_settings["badges_csv"] = value
                elif key == "shop_deal_title_template" and value:
                    shop_offer_settings["deal_title_template"] = value
                elif key == "shop_deal_subtitle" and value:
                    shop_offer_settings["deal_subtitle"] = value
                elif key == "shop_deal_cta_label" and value:
                    shop_offer_settings["deal_cta_label"] = value
                elif key == "shop_offer_cards_json" and value:
                    try:
                        parsed_cards = json.loads(value)
                        if isinstance(parsed_cards, list):
                            normalized = []
                            for card in parsed_cards[:3]:
                                if not isinstance(card, dict):
                                    continue
                                try:
                                    discount_percent = int(str(card.get("discount_percent") or "0").replace("%", "").strip() or "0")
                                except (TypeError, ValueError):
                                    discount_percent = 0
                                normalized.append({
                                    "title": str(card.get("title") or ""),
                                    "subtitle": str(card.get("subtitle") or ""),
                                    "badge": str(card.get("badge") or ""),
                                    "button_label": str(card.get("button_label") or "Click to More"),
                                    "bg_image_url": str(card.get("bg_image_url") or ""),
                                    "product_ids": [str(pid) for pid in (card.get("product_ids") or []) if pid],
                                    "discount_percent": max(0, min(90, discount_percent)),
                                    "start_at": str(card.get("start_at") or ""),
                                    "end_at": str(card.get("end_at") or ""),
                                    "is_active": bool(card.get("is_active", False)),
                                    "status": str(card.get("status") or ("active" if card.get("is_active") else "inactive")),
                                    "created_by": str(card.get("created_by") or ""),
                                    "created_at": str(card.get("created_at") or ""),
                                    "updated_by": str(card.get("updated_by") or ""),
                                    "updated_at": str(card.get("updated_at") or ""),
                                })
                            if normalized:
                                while len(normalized) < 3:
                                    normalized.append({
                                        "title": "",
                                        "subtitle": "",
                                        "badge": "",
                                        "button_label": "Click to More",
                                        "bg_image_url": "",
                                        "product_ids": [],
                                        "discount_percent": 0,
                                        "start_at": "",
                                        "end_at": "",
                                        "is_active": False,
                                        "status": "inactive",
                                        "created_by": "",
                                        "created_at": "",
                                        "updated_by": "",
                                        "updated_at": "",
                                    })
                                shop_offer_settings["cards"] = normalized
                    except Exception:
                        pass

            return {
                "hero_images": hero_images,
                "shop_promo_settings": shop_promo_settings,
                "shop_offer_settings": shop_offer_settings,
            }
        except Exception:
            return {
                "hero_images": {},
                "shop_promo_settings": {
                    "title_template": "{category} Collection",
                    "subtitle_template": "Premium handcrafted pieces in this category",
                },
                "shop_offer_settings": {
                    "title_template": "{name} Offer",
                    "subtitle_template": "Explore our collection",
                    "button_label": "Click to More",
                    "badges_csv": "New Arrivals,Trending,Best Seller",
                    "deal_title_template": "{name} - Up to {discount}% Off",
                    "deal_subtitle": "Handcrafted to order, limited availability",
                    "deal_cta_label": "Shop the Deal ->",
                    "cards": [
                        {
                            "title": "Custom Furniture Offer",
                            "subtitle": "Tables, shelves & wardrobes",
                            "badge": "New Arrivals",
                            "button_label": "Click to More",
                            "bg_image_url": "",
                            "product_ids": [],
                            "discount_percent": 15,
                            "start_at": "",
                            "end_at": "",
                            "is_active": False,
                            "status": "inactive",
                            "created_by": "",
                            "created_at": "",
                            "updated_by": "",
                            "updated_at": "",
                        },
                        {
                            "title": "Home Decor Offer",
                            "subtitle": "Wall art, clocks & accents",
                            "badge": "Trending",
                            "button_label": "Click to More",
                            "bg_image_url": "",
                            "product_ids": [],
                            "discount_percent": 20,
                            "start_at": "",
                            "end_at": "",
                            "is_active": False,
                            "status": "inactive",
                            "created_by": "",
                            "created_at": "",
                            "updated_by": "",
                            "updated_at": "",
                        },
                        {
                            "title": "CNC Creations Offer",
                            "subtitle": "Precision-routed designs",
                            "badge": "Best Seller",
                            "button_label": "Click to More",
                            "bg_image_url": "",
                            "product_ids": [],
                            "discount_percent": 25,
                            "start_at": "",
                            "end_at": "",
                            "is_active": False,
                            "status": "inactive",
                            "created_by": "",
                            "created_at": "",
                            "updated_by": "",
                            "updated_at": "",
                        },
                    ],
                },
            }

    logger.info("app_created", config=config_name, mode="normal")


def _register_blueprints(app: Flask):
    """Register all module blueprints."""
    from auth.controllers import auth_bp
    from products.controllers import products_bp, admin_products_bp
    from orders.controllers import orders_bp, admin_orders_bp
    from payments.webhooks import webhooks_bp
    from rules_engine.controllers import rules_bp
    from theme_engine.controllers import theme_bp
    from social_agent.controllers import social_bp
    from bookings.module import bookings_bp, admin_bookings_bp
    from customers.module import customers_bp, admin_customers_bp
    from communications.module import notifications_bp
    from cms.module import cms_public_bp, cms_admin_bp
    from analytics.module import analytics_bp
    from admin.module import settings_bp, flags_bp, roles_bp, staff_bp, audit_bp
    from ai.module import ai_bp
    from page_editor import page_editor_bp, page_editor_public_bp

    blueprints = [
        # Public / customer-facing
        auth_bp,
        products_bp,
        orders_bp,
        bookings_bp,
        customers_bp,
        notifications_bp,
        cms_public_bp,
        page_editor_public_bp,
        social_bp,
        webhooks_bp,

        # Admin
        admin_products_bp,
        admin_orders_bp,
        admin_bookings_bp,
        admin_customers_bp,
        cms_admin_bp,
        analytics_bp,
        settings_bp,
        flags_bp,
        roles_bp,
        staff_bp,
        audit_bp,
        rules_bp,
        theme_bp,
        ai_bp,
        page_editor_bp,
    ]

    # Page routes (template views)
    from views import pages_bp
    blueprints.append(pages_bp)

    for bp in blueprints:
        app.register_blueprint(bp)
        logger.debug("blueprint_registered", name=bp.name, prefix=bp.url_prefix)

    # ── Developer Tools (Development Only) ──
    if app.config.get('ENABLE_DEV_TOOLS', False):
        from dev_tools import dev_tools_bp
        app.register_blueprint(dev_tools_bp, url_prefix='/api/dev')
        logger.info("dev_tools_enabled", prefix='/api/dev')

    # ── Testing Dashboard (Development Only) ──
    _register_testing_routes(app)


def _register_testing_routes(app: Flask):
    """Register live testing dashboard routes for development."""
    from flask import render_template, request, jsonify, send_file
    from test_inspector import PageInspector
    import json
    from pathlib import Path

    @app.route('/test-dashboard')
    def test_dashboard():
        """Live testing dashboard for viewing and analyzing pages"""
        return render_template('test_dashboard.html')

    @app.route('/api/test/analyze')
    def analyze_page():
        """Analyze a page and return structure + suggestions"""
        url = request.args.get('url', '/')

        try:
            inspector = PageInspector()
            page_data = inspector.fetch_page(url)

            if 'error' in page_data:
                return jsonify({
                    "error": page_data['error'],
                    "url": url,
                    "suggestions": [],
                    "structure": {}
                }), 500

            suggestions = inspector.suggest_improvements(page_data)

            return jsonify({
                "url": page_data['url'],
                "title": page_data.get('title', 'Untitled'),
                "status_code": page_data.get('status_code', 200),
                "structure": page_data.get('structure', {}),
                "suggestions": suggestions,
                "class_count": len(page_data['styles']['computed_classes']),
                "inline_styles": len(page_data['styles']['inline'])
            })
        except Exception as e:
            logger.error("test_analysis_failed", error=str(e))
            return jsonify({
                "error": str(e),
                "url": url,
                "suggestions": [],
                "structure": {}
            }), 500

    @app.route('/api/test/export')
    def export_test_results():
        """Export test results as JSON"""
        results_file = Path('test_results.json')
        if results_file.exists():
            return send_file(results_file, as_attachment=True, download_name='makeinwood_test_results.json')
        else:
            return jsonify({"error": "No test results found. Run test_inspector.py first."}), 404


def _register_error_handlers(app: Flask):
    """Global error handlers for consistent API responses."""

    @app.errorhandler(MakeInWoodError)
    def handle_app_error(error):
        return error_response(
            message=error.message,
            status_code=error.status_code,
            error_code=error.error_code,
        )

    @app.errorhandler(400)
    def handle_400(error):
        return error_response(message="Bad request.", status_code=400)

    @app.errorhandler(404)
    def handle_404(error):
        return error_response(message="Resource not found.", status_code=404)

    @app.errorhandler(405)
    def handle_405(error):
        return error_response(message="Method not allowed.", status_code=405)

    @app.errorhandler(429)
    def handle_429(error):
        return error_response(message="Rate limit exceeded. Please try again later.", status_code=429)

    @app.errorhandler(500)
    def handle_500(error):
        logger.error("unhandled_error", error=str(error))
        return error_response(message="Internal server error.", status_code=500)
