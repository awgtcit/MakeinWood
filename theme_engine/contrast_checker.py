"""
MakeinWood — WCAG Contrast Checker
Ensures text/background combinations meet accessibility requirements.
"""
import math


def relative_luminance(hex_color: str) -> float:
    """
    Calculate relative luminance of a color per WCAG 2.1.
    https://www.w3.org/TR/WCAG21/#dfn-relative-luminance
    """
    r, g, b = hex_to_rgb(hex_color)
    rs, gs, bs = r / 255, g / 255, b / 255

    def linearize(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * linearize(rs) + 0.7152 * linearize(gs) + 0.0722 * linearize(bs)


def contrast_ratio(color1: str, color2: str) -> float:
    """Calculate WCAG contrast ratio between two hex colors."""
    l1 = relative_luminance(color1)
    l2 = relative_luminance(color2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def meets_aa(foreground: str, background: str, large_text: bool = False) -> bool:
    """Check if color pair meets WCAG AA (4.5:1, or 3:1 for large text)."""
    ratio = contrast_ratio(foreground, background)
    threshold = 3.0 if large_text else 4.5
    return ratio >= threshold


def meets_aaa(foreground: str, background: str, large_text: bool = False) -> bool:
    """Check if color pair meets WCAG AAA (7:1, or 4.5:1 for large text)."""
    ratio = contrast_ratio(foreground, background)
    threshold = 4.5 if large_text else 7.0
    return ratio >= threshold


def find_accessible_pair(candidates: list, background: str, target: str = "AA") -> dict:
    """
    Given candidate foreground colors and a background,
    return the first pair meeting the target WCAG level.
    """
    check = meets_aaa if target == "AAA" else meets_aa
    for color in candidates:
        if check(color, background):
            return {
                "foreground": color,
                "background": background,
                "ratio": contrast_ratio(color, background),
                "level": target,
            }
    return None


def adjust_for_contrast(foreground: str, background: str, target_ratio: float = 4.5) -> str:
    """
    Darken or lighten a foreground color until it meets the target contrast
    ratio against the background.
    """
    bg_lum = relative_luminance(background)
    fg_r, fg_g, fg_b = hex_to_rgb(foreground)

    # Determine direction: darken if bg is light, lighten if bg is dark
    darken = bg_lum > 0.5

    for step in range(50):
        factor = 1 - (step * 0.02) if darken else 1 + (step * 0.02)
        new_r = max(0, min(255, int(fg_r * factor)))
        new_g = max(0, min(255, int(fg_g * factor)))
        new_b = max(0, min(255, int(fg_b * factor)))
        candidate = "#{:02X}{:02X}{:02X}".format(new_r, new_g, new_b)

        if contrast_ratio(candidate, background) >= target_ratio:
            return candidate

    # Fallback: black or white
    return "#000000" if darken else "#FFFFFF"


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert hex color to RGB tuple."""
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Convert RGB values to hex string."""
    return "#{:02X}{:02X}{:02X}".format(r, g, b)


def lighten(hex_color: str, amount: float = 0.2) -> str:
    """Lighten a color by mixing with white."""
    r, g, b = hex_to_rgb(hex_color)
    r = int(r + (255 - r) * amount)
    g = int(g + (255 - g) * amount)
    b = int(b + (255 - b) * amount)
    return rgb_to_hex(r, g, b)


def darken(hex_color: str, amount: float = 0.2) -> str:
    """Darken a color by mixing with black."""
    r, g, b = hex_to_rgb(hex_color)
    r = int(r * (1 - amount))
    g = int(g * (1 - amount))
    b = int(b * (1 - amount))
    return rgb_to_hex(r, g, b)
