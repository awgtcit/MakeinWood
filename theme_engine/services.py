"""
MakeinWood — Theme Engine Service
Orchestrates logo upload → color extraction → token generation → persistence.
"""
import json
import uuid
import structlog
from flask import current_app
from theme_engine.color_extractor import extract_colors
from theme_engine.token_generator import generate_tokens, generate_css_custom_properties
from common.transaction import TransactionManager, ReadOnlyConnection
from common.audit import audit_log

logger = structlog.get_logger(__name__)


class ThemeService:
    """Handles theme generation and persistence."""

    def generate_from_logo(self, image_data: bytes, style_override: str = None,
                           actor_id: str = None) -> dict:
        """
        Full pipeline: logo bytes → colors → tokens → CSS → DB.
        Returns the generated theme record.
        """
        # Step 1: Extract colors
        colors = extract_colors(image_data, n_colors=5)

        # Step 2: Generate tokens
        tokens = generate_tokens(colors, style_direction=style_override)

        # Step 3: Generate CSS
        css = generate_css_custom_properties(tokens)

        # Step 4: Persist
        theme_id = str(uuid.uuid4())
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute(
                """
                INSERT INTO themes (id, name, extracted_colors, design_tokens_json, css_variables,
                                    is_active, created_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 0, ?, GETUTCDATE(), GETUTCDATE())
                """,
                (
                    theme_id,
                    f"Auto-generated ({tokens['meta']['style_direction']})",
                    json.dumps(colors),
                    json.dumps(tokens),
                    css,
                    actor_id,
                ),
            )
            txn.commit()

        audit_log("theme.generated", resource_type="theme", resource_id=theme_id,
                  details={"style": tokens["meta"]["style_direction"],
                           "primary": tokens["colors"]["primary"]["base"]},
                  actor_id=actor_id)

        return {
            "id": theme_id,
            "colors": colors,
            "tokens": tokens,
            "css": css,
        }

    def activate_theme(self, theme_id: str, actor_id: str = None):
        """Set a theme as the active store theme (deactivates others)."""
        with TransactionManager() as txn:
            cursor = txn.cursor()
            # Deactivate all
            cursor.execute("UPDATE themes SET is_active = 0, updated_at = GETUTCDATE()")
            # Activate the selected one
            cursor.execute(
                "UPDATE themes SET is_active = 1, updated_at = GETUTCDATE() WHERE id = ?",
                (theme_id,),
            )
            txn.commit()

        audit_log("theme.activated", resource_type="theme", resource_id=theme_id,
                  actor_id=actor_id)

    def get_active_theme(self) -> dict:
        """Return the currently active theme tokens."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, design_tokens_json, css_variables FROM themes WHERE is_active = 1"
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "id": row[0],
                "name": row[1],
                "tokens": json.loads(row[2]),
                "css": row[3],
            }

    def list_themes(self) -> list:
        """List all saved themes."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, is_active, created_at FROM themes ORDER BY created_at DESC"
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
