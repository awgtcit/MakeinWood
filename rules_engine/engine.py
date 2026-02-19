"""
MakeinWood — Business Rules Engine
Evaluates configurable business rules for governance decisions.
"""
import json
import operator
import structlog
from dataclasses import dataclass, field
from typing import List, Optional
from common.transaction import ReadOnlyConnection
from common.audit import audit_log

logger = structlog.get_logger(__name__)


@dataclass
class RuleResult:
    """Result of a rule evaluation."""
    allowed: bool
    rule_name: str
    reason: str = ""
    actions: list = field(default_factory=list)
    details: list = field(default_factory=list)


OPERATORS = {
    "eq": operator.eq,
    "neq": operator.ne,
    "gt": operator.gt,
    "gte": operator.ge,
    "lt": operator.lt,
    "lte": operator.le,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
    "contains": lambda a, b: b in str(a),
    "starts_with": lambda a, b: str(a).startswith(str(b)),
}


class RulesEngine:
    """
    Evaluates business rules stored in the database.
    
    Rules are JSON structures with conditions and actions.
    Categories: payment, cod, refund, pricing, shipping, fraud.
    """

    def evaluate(self, category: str, context: dict) -> RuleResult:
        """
        Evaluate all active rules in a category against the given context.
        Returns the first matching rule's result, or default ALLOW.
        """
        rules = self._load_rules(category)
        evaluation_trace = []

        for rule in rules:
            try:
                conditions = json.loads(rule["conditions"]) if isinstance(rule["conditions"], str) else rule["conditions"]
                actions = json.loads(rule["actions"]) if isinstance(rule["actions"], str) else rule["actions"]

                match, detail = self._evaluate_conditions(conditions, context)
                evaluation_trace.append({
                    "rule": rule["name"],
                    "result": "PASS" if match else "FAIL",
                    "detail": detail,
                })

                if match:
                    result = self._build_result(rule, actions, evaluation_trace)
                    logger.info(
                        "rule_matched",
                        category=category,
                        rule=rule["name"],
                        allowed=result.allowed,
                    )
                    return result

            except Exception as e:
                logger.error("rule_evaluation_error", rule=rule["name"], error=str(e))
                evaluation_trace.append({
                    "rule": rule["name"],
                    "result": "ERROR",
                    "detail": str(e),
                })

        # Default: allow if no rule matched
        return RuleResult(
            allowed=True,
            rule_name="default",
            reason="No matching rule; default policy is ALLOW",
            details=evaluation_trace,
        )

    def dry_run(self, category: str, context: dict) -> dict:
        """Evaluate rules without side effects (for admin testing)."""
        result = self.evaluate(category, context)
        return {
            "result": "ALLOW" if result.allowed else "DENY",
            "rule": result.rule_name,
            "reason": result.reason,
            "rules_evaluated": result.details,
            "actions": result.actions,
        }

    def _load_rules(self, category: str) -> list:
        """Load active rules for a category, sorted by priority."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, description, conditions, actions, priority
                FROM business_rules
                WHERE category = ? AND is_active = 1
                ORDER BY priority ASC
                """,
                (category,),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def _evaluate_conditions(self, conditions: dict, context: dict) -> tuple:
        """
        Recursively evaluate a conditions block.
        Returns (match: bool, detail: str).
        
        Format:
        {
            "ALL": [  // ALL conditions must pass
                {"field": "order.total", "operator": "lte", "value": 5000},
                {"field": "shipping.country_code", "operator": "in", "value": ["IN", "AE"]}
            ]
        }
        or:
        {
            "ANY": [  // At least one must pass
                {"field": "...", "operator": "...", "value": "..."}
            ]
        }
        """
        if "ALL" in conditions:
            details = []
            for cond in conditions["ALL"]:
                if "ALL" in cond or "ANY" in cond:
                    match, detail = self._evaluate_conditions(cond, context)
                else:
                    match, detail = self._evaluate_single(cond, context)
                details.append(detail)
                if not match:
                    return False, f"FAILED: {detail}"
            return True, " AND ".join(details)

        elif "ANY" in conditions:
            details = []
            for cond in conditions["ANY"]:
                if "ALL" in cond or "ANY" in cond:
                    match, detail = self._evaluate_conditions(cond, context)
                else:
                    match, detail = self._evaluate_single(cond, context)
                details.append(detail)
                if match:
                    return True, f"MATCHED: {detail}"
            return False, f"NONE matched: {', '.join(details)}"

        else:
            # Single condition
            return self._evaluate_single(conditions, context)

    def _evaluate_single(self, condition: dict, context: dict) -> tuple:
        """Evaluate a single condition."""
        field_path = condition["field"]
        op_name = condition["operator"]
        expected = condition["value"]

        # Resolve field value from context (dot notation)
        actual = self._resolve_field(field_path, context)
        op = OPERATORS.get(op_name)

        if op is None:
            return False, f"Unknown operator: {op_name}"

        try:
            result = op(actual, expected)
            detail = f"{field_path} ({actual}) {op_name} {expected} → {'PASS' if result else 'FAIL'}"
            return result, detail
        except Exception as e:
            return False, f"Error evaluating {field_path}: {e}"

    def _resolve_field(self, field_path: str, context: dict):
        """Resolve a dotted field path from context dict."""
        parts = field_path.split(".")
        value = context
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return None
        return value

    def _build_result(self, rule: dict, actions: list, trace: list) -> RuleResult:
        """Build a RuleResult from matched rule actions."""
        allowed = True
        reason = rule.get("description", rule["name"])
        processed_actions = []

        for action in actions:
            action_type = action.get("type", "").upper()
            if action_type in ("DENY", "HOLD"):
                allowed = False
                reason = action.get("message", reason)
            elif action_type == "ALLOW":
                allowed = True
            elif action_type == "AUTO_APPROVE":
                allowed = True
            processed_actions.append(action)

        return RuleResult(
            allowed=allowed,
            rule_name=rule["name"],
            reason=reason,
            actions=processed_actions,
            details=trace,
        )
