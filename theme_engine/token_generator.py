"""
MakeinWood — Design Token Generator
Converts extracted colors into a full design token system.
"""
import json
import structlog
from theme_engine.contrast_checker import (
    lighten, darken, contrast_ratio, adjust_for_contrast, meets_aa
)

logger = structlog.get_logger(__name__)


# Style inference based on dominant color characteristics
STYLE_MAP = {
    "luxury-artisan": {
        "border_radius": "2px",
        "font_heading": "'Playfair Display', serif",
        "font_body": "'Source Sans 3', sans-serif",
        "shadow": "0 4px 6px rgba(0,0,0,0.07)",
        "spacing_unit": "8px",
    },
    "modern-minimal": {
        "border_radius": "8px",
        "font_heading": "'Inter', sans-serif",
        "font_body": "'Inter', sans-serif",
        "shadow": "0 1px 3px rgba(0,0,0,0.04)",
        "spacing_unit": "8px",
    },
    "rustic-natural": {
        "border_radius": "4px",
        "font_heading": "'Merriweather', serif",
        "font_body": "'Open Sans', sans-serif",
        "shadow": "0 2px 8px rgba(0,0,0,0.10)",
        "spacing_unit": "8px",
    },
}


def generate_tokens(extracted_colors: list, style_direction: str = None) -> dict:
    """
    Generate a complete design token JSON from extracted colors.
    
    Args:
        extracted_colors: List from color_extractor.extract_colors()
        style_direction: Override style ("luxury-artisan", "modern-minimal", "rustic-natural")
        
    Returns:
        Complete design token dictionary.
    """
    if not extracted_colors or len(extracted_colors) < 2:
        return _fallback_tokens()

    # Pick primary, secondary, accent from top colors
    primary = extracted_colors[0]["hex"]
    secondary = extracted_colors[1]["hex"] if len(extracted_colors) > 1 else darken(primary, 0.3)
    accent = extracted_colors[2]["hex"] if len(extracted_colors) > 2 else lighten(primary, 0.4)

    # Derive neutral palette
    neutral_light = lighten(primary, 0.85)
    neutral_dark = darken(primary, 0.8)

    # Ensure text is readable
    text_on_light = adjust_for_contrast(neutral_dark, neutral_light, 7.0)
    text_on_dark = adjust_for_contrast(neutral_light, neutral_dark, 7.0)

    # Auto-detect style if not specified
    if not style_direction:
        style_direction = _infer_style(extracted_colors)

    style = STYLE_MAP.get(style_direction, STYLE_MAP["luxury-artisan"])

    tokens = {
        "meta": {
            "version": "1.0.0",
            "generator": "MakeinWood Theme Engine",
            "style_direction": style_direction,
        },
        "colors": {
            "primary": {
                "base": primary,
                "light": lighten(primary, 0.3),
                "dark": darken(primary, 0.3),
                "contrast": text_on_dark if _is_dark(primary) else text_on_light,
            },
            "secondary": {
                "base": secondary,
                "light": lighten(secondary, 0.3),
                "dark": darken(secondary, 0.3),
                "contrast": text_on_dark if _is_dark(secondary) else text_on_light,
            },
            "accent": {
                "base": accent,
                "light": lighten(accent, 0.3),
                "dark": darken(accent, 0.3),
                "contrast": text_on_dark if _is_dark(accent) else text_on_light,
            },
            "neutral": {
                "50": lighten(primary, 0.92),
                "100": lighten(primary, 0.85),
                "200": lighten(primary, 0.70),
                "300": lighten(primary, 0.50),
                "400": lighten(primary, 0.30),
                "500": primary,
                "600": darken(primary, 0.15),
                "700": darken(primary, 0.30),
                "800": darken(primary, 0.50),
                "900": darken(primary, 0.70),
            },
            "semantic": {
                "success": "#2E7D32",
                "warning": "#F9A825",
                "error": "#C62828",
                "info": "#1565C0",
            },
            "background": {
                "primary": neutral_light,
                "secondary": "#FFFFFF",
                "card": "#FFFFFF",
                "overlay": "rgba(0,0,0,0.5)",
            },
            "text": {
                "primary": text_on_light,
                "secondary": lighten(text_on_light, 0.3),
                "disabled": lighten(text_on_light, 0.5),
                "inverse": text_on_dark,
            },
        },
        "typography": {
            "font_heading": style["font_heading"],
            "font_body": style["font_body"],
            "scale": {
                "h1": "2.488rem",
                "h2": "2.074rem",
                "h3": "1.728rem",
                "h4": "1.44rem",
                "h5": "1.2rem",
                "body": "1rem",
                "small": "0.833rem",
                "caption": "0.694rem",
            },
            "weight": {
                "light": 300,
                "regular": 400,
                "medium": 500,
                "semibold": 600,
                "bold": 700,
            },
            "line_height": {
                "tight": 1.25,
                "normal": 1.5,
                "relaxed": 1.75,
            },
        },
        "spacing": {
            "unit": style["spacing_unit"],
            "xs": "4px",
            "sm": "8px",
            "md": "16px",
            "lg": "24px",
            "xl": "32px",
            "xxl": "48px",
        },
        "borders": {
            "radius": {
                "sm": style["border_radius"],
                "md": str(int(style["border_radius"].replace("px", "")) * 2) + "px",
                "lg": str(int(style["border_radius"].replace("px", "")) * 4) + "px",
                "full": "9999px",
            },
            "width": {
                "thin": "1px",
                "medium": "2px",
                "thick": "3px",
            },
        },
        "shadows": {
            "sm": style["shadow"],
            "md": style["shadow"].replace("6px", "12px"),
            "lg": style["shadow"].replace("6px", "24px"),
            "none": "none",
        },
        "breakpoints": {
            "sm": "640px",
            "md": "768px",
            "lg": "1024px",
            "xl": "1280px",
        },
        "transitions": {
            "fast": "150ms ease",
            "normal": "300ms ease",
            "slow": "500ms ease",
        },
    }

    # Validate accessibility
    _validate_contrast(tokens)

    logger.info("tokens_generated", style=style_direction, primary=primary)
    return tokens


def generate_css_custom_properties(tokens: dict) -> str:
    """Convert token dict to CSS custom properties."""
    lines = [":root {"]
    colors = tokens.get("colors", {})

    for group_name, group in colors.items():
        if isinstance(group, dict):
            for key, value in group.items():
                if isinstance(value, str):
                    lines.append(f"  --color-{group_name}-{key}: {value};")

    typo = tokens.get("typography", {})
    lines.append(f"  --font-heading: {typo.get('font_heading', 'serif')};")
    lines.append(f"  --font-body: {typo.get('font_body', 'sans-serif')};")

    spacing = tokens.get("spacing", {})
    for key, value in spacing.items():
        if isinstance(value, str):
            lines.append(f"  --spacing-{key}: {value};")

    borders = tokens.get("borders", {}).get("radius", {})
    for key, value in borders.items():
        lines.append(f"  --radius-{key}: {value};")

    shadows = tokens.get("shadows", {})
    for key, value in shadows.items():
        if isinstance(value, str):
            lines.append(f"  --shadow-{key}: {value};")

    lines.append("}")
    return "\n".join(lines)


def _is_dark(hex_color: str) -> bool:
    """Check if a color is perceptually dark."""
    from theme_engine.contrast_checker import relative_luminance
    return relative_luminance(hex_color) < 0.5


def _infer_style(colors: list) -> str:
    """Infer style direction from color characteristics."""
    from theme_engine.contrast_checker import hex_to_rgb
    dominant = colors[0]
    r, g, b = hex_to_rgb(dominant["hex"])

    # Warm earthy tones → luxury-artisan
    warmth = (r - b)
    saturation = max(r, g, b) - min(r, g, b)

    if warmth > 30 and saturation > 50:
        return "luxury-artisan"
    elif saturation < 30:
        return "modern-minimal"
    else:
        return "rustic-natural"


def _validate_contrast(tokens: dict):
    """Log warnings for any failing WCAG AA contrasts."""
    text_primary = tokens["colors"]["text"]["primary"]
    bg_primary = tokens["colors"]["background"]["primary"]

    ratio = contrast_ratio(text_primary, bg_primary)
    if ratio < 4.5:
        logger.warning(
            "contrast_warning",
            text=text_primary,
            background=bg_primary,
            ratio=ratio,
            required=4.5,
        )


def _fallback_tokens() -> dict:
    """Return safe default tokens when color extraction fails."""
    return generate_tokens(
        [
            {"hex": "#6A4A2F", "rgb": [106, 74, 47], "percentage": 0.35},
            {"hex": "#553A24", "rgb": [85, 58, 36], "percentage": 0.25},
            {"hex": "#708C76", "rgb": [112, 140, 118], "percentage": 0.20},
        ],
        style_direction="luxury-artisan",
    )
