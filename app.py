"""
MakeinWood — Flask Application Factory

Dual-mode boot:
  • Setup mode  — first run (no instance/config.json or setup_complete=false).
                  Only serves the setup wizard; no DB pool, no API blueprints.
  • Normal mode — fully configured. Loads DB pool, all 25 blueprints, CORS,
                  rate limiter, error handlers, etc.
"""
import os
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
    limiter = Limiter(
        key_func=get_remote_address,
        app=app,
        default_limits=["200 per minute"],
        storage_uri=app.config.get("REDIS_URL", "memory://"),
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
