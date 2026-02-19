"""
MakeinWood — Rules Engine Controllers
Admin endpoints for managing and testing business rules.
"""
import json
from flask import Blueprint, request, g
from rules_engine.engine import RulesEngine
from auth.decorators import require_permissions
from common.responses import success_response
from common.transaction import TransactionManager, ReadOnlyConnection
from common.audit import audit_log

rules_bp = Blueprint("rules", __name__, url_prefix="/api/v1/admin/rules")
engine = RulesEngine()


@rules_bp.route("", methods=["GET"])
@require_permissions("settings.view")
def list_rules():
    """List all business rules, optionally filtered by category."""
    category = request.args.get("category")
    with ReadOnlyConnection() as conn:
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM business_rules WHERE category = ? ORDER BY priority",
                (category,),
            )
        else:
            cursor.execute("SELECT * FROM business_rules ORDER BY category, priority")
        columns = [desc[0] for desc in cursor.description]
        rules = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return success_response(data=rules)


@rules_bp.route("", methods=["POST"])
@require_permissions("settings.create")
def create_rule():
    """Create a new business rule."""
    data = request.get_json(silent=True) or {}
    import uuid

    rule_id = None
    with TransactionManager() as txn:
        cursor = txn.cursor()
        cursor.execute(
            """
            INSERT INTO business_rules 
                (category, name, description, conditions, actions, priority, is_active, created_by, created_at, updated_at)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
            """,
            (
                data["category"], data["name"], data.get("description", ""),
                json.dumps(data["conditions"]), json.dumps(data["actions"]),
                data.get("priority", 100), data.get("is_active", True),
                g.current_user_id,
            ),
        )
        rule_id = cursor.fetchone()[0]
        txn.commit()

    audit_log("rule.created", resource_type="business_rule", resource_id=str(rule_id),
              details={"name": data["name"], "category": data["category"]},
              actor_id=g.current_user_id)

    return success_response(data={"id": rule_id}, message="Rule created.", status_code=201)


@rules_bp.route("/<int:rule_id>/test", methods=["POST"])
@require_permissions("settings.view")
def test_rule(rule_id):
    """Dry-run a rule category with test context."""
    data = request.get_json(silent=True) or {}
    category = data.get("category")
    context = data.get("context", {})

    if not category:
        from common.exceptions import ValidationError
        raise ValidationError("Category is required.")

    result = engine.dry_run(category, context)
    return success_response(data=result)
