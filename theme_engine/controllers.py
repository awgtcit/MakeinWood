"""
MakeinWood — Theme Engine Controllers
Admin endpoints for generating and managing themes.
"""
from flask import Blueprint, request, g
from theme_engine.services import ThemeService
from auth.decorators import require_permissions
from common.responses import success_response
from common.exceptions import ValidationError, NotFoundError

theme_bp = Blueprint("themes", __name__, url_prefix="/api/v1/admin/themes")
theme_service = ThemeService()


@theme_bp.route("/generate", methods=["POST"])
@require_permissions("settings.create")
def generate_theme():
    """Upload a logo image and generate a theme."""
    if "logo" not in request.files:
        raise ValidationError("Logo image file is required (field: 'logo').")

    logo_file = request.files["logo"]
    if not logo_file.filename:
        raise ValidationError("No file selected.")

    allowed = {"png", "jpg", "jpeg", "svg", "webp"}
    ext = logo_file.filename.rsplit(".", 1)[-1].lower() if "." in logo_file.filename else ""
    if ext not in allowed:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {', '.join(allowed)}")

    style = request.form.get("style_direction")  # optional override
    image_data = logo_file.read()

    result = theme_service.generate_from_logo(
        image_data, style_override=style, actor_id=g.current_user_id
    )
    return success_response(data=result, message="Theme generated successfully.", status_code=201)


@theme_bp.route("", methods=["GET"])
@require_permissions("settings.view")
def list_themes():
    """List all saved themes."""
    themes = theme_service.list_themes()
    return success_response(data=themes)


@theme_bp.route("/active", methods=["GET"])
def get_active_theme():
    """Get the currently active theme (public endpoint for frontend)."""
    theme = theme_service.get_active_theme()
    if not theme:
        raise NotFoundError("No active theme configured.")
    return success_response(data=theme)


@theme_bp.route("/<theme_id>/activate", methods=["POST"])
@require_permissions("settings.create")
def activate_theme(theme_id):
    """Activate a theme as the store theme."""
    theme_service.activate_theme(theme_id, actor_id=g.current_user_id)
    return success_response(message="Theme activated.")
