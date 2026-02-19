"""
MakeinWood — Analytics Module
Dashboard metrics, revenue reports, product analytics, and AI insights.
"""
import json
import structlog
from flask import Blueprint, request, g, current_app
from common.transaction import ReadOnlyConnection
from common.responses import success_response
from auth.decorators import require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Analytics Service
# ──────────────────────────────────────────────

class AnalyticsService:
    def dashboard_summary(self, period="30d"):
        """KPI summary for the admin dashboard."""
        days = int(period.replace("d", "")) if period.endswith("d") else 30

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()

            # Revenue
            cursor.execute(
                """
                SELECT ISNULL(SUM(total_amount), 0) AS revenue,
                       COUNT(*) AS order_count,
                       ISNULL(AVG(total_amount), 0) AS avg_order_value
                FROM orders
                WHERE created_at >= DATEADD(day, ?, GETUTCDATE())
                AND payment_status = 'paid'
                """,
                (-days,),
            )
            revenue_row = cursor.fetchone()

            # New customers
            cursor.execute(
                "SELECT COUNT(*) FROM users WHERE created_at >= DATEADD(day, ?, GETUTCDATE())",
                (-days,),
            )
            new_customers = cursor.fetchone()[0]

            # Active social conversations
            cursor.execute(
                """
                SELECT COUNT(DISTINCT session_id) FROM conversation_messages
                WHERE created_at >= DATEADD(day, ?, GETUTCDATE())
                """,
                (-days,),
            )
            social_conversations = cursor.fetchone()[0]

            # Pending orders
            cursor.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'")
            pending_orders = cursor.fetchone()[0]

            # Low-stock products
            cursor.execute(
                "SELECT COUNT(*) FROM products WHERE stock_quantity > 0 AND stock_quantity <= 5 AND status = 'active'"
            )
            low_stock = cursor.fetchone()[0]

        return {
            "period": period,
            "revenue": float(revenue_row[0]),
            "order_count": revenue_row[1],
            "avg_order_value": round(float(revenue_row[2]), 2),
            "new_customers": new_customers,
            "social_conversations": social_conversations,
            "pending_orders": pending_orders,
            "low_stock_products": low_stock,
        }

    def revenue_by_period(self, group_by="day", days=30):
        """Revenue breakdown by day/week/month."""
        if group_by == "day":
            date_format = "CONVERT(date, created_at)"
        elif group_by == "week":
            date_format = "DATEADD(week, DATEDIFF(week, 0, created_at), 0)"
        else:
            date_format = "DATEFROMPARTS(YEAR(created_at), MONTH(created_at), 1)"

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                SELECT {date_format} AS period,
                       SUM(total_amount) AS revenue,
                       COUNT(*) AS orders
                FROM orders
                WHERE created_at >= DATEADD(day, ?, GETUTCDATE())
                AND payment_status = 'paid'
                GROUP BY {date_format}
                ORDER BY period
                """,
                (-days,),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def top_products(self, limit=10, days=30):
        """Top-selling products by revenue."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT TOP (?) p.id, p.name, SUM(oi.quantity) AS units_sold,
                       SUM(oi.total) AS revenue
                FROM order_items oi
                JOIN products p ON oi.product_id = p.id
                JOIN orders o ON oi.order_id = o.id
                WHERE o.created_at >= DATEADD(day, ?, GETUTCDATE())
                AND o.payment_status = 'paid'
                GROUP BY p.id, p.name
                ORDER BY revenue DESC
                """,
                (limit, -days),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def channel_breakdown(self, days=30):
        """Order distribution by sales channel."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ISNULL(channel, 'web') AS channel,
                       COUNT(*) AS orders,
                       SUM(total_amount) AS revenue
                FROM orders
                WHERE created_at >= DATEADD(day, ?, GETUTCDATE())
                AND payment_status = 'paid'
                GROUP BY ISNULL(channel, 'web')
                """,
                (-days,),
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def social_agent_stats(self, days=30):
        """AI social agent performance metrics."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()

            # Total conversations
            cursor.execute(
                """
                SELECT COUNT(DISTINCT session_id) AS total_sessions,
                       COUNT(*) AS total_messages,
                       AVG(CASE WHEN conversation_state = 'COMPLETED' THEN 1.0 ELSE 0.0 END) AS completion_rate
                FROM conversation_messages
                WHERE created_at >= DATEADD(day, ?, GETUTCDATE())
                """,
                (-days,),
            )
            row = cursor.fetchone()

            # Escalation count
            cursor.execute(
                """
                SELECT COUNT(DISTINCT session_id) FROM conversation_messages
                WHERE conversation_state = 'ESCALATED'
                AND created_at >= DATEADD(day, ?, GETUTCDATE())
                """,
                (-days,),
            )
            escalations = cursor.fetchone()[0]

        return {
            "total_sessions": row[0],
            "total_messages": row[1],
            "completion_rate": round(float(row[2] or 0) * 100, 1),
            "escalations": escalations,
        }


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/v1/admin/analytics")
analytics_service = AnalyticsService()


@analytics_bp.route("/dashboard", methods=["GET"])
@require_permissions("analytics.view")
def dashboard():
    period = request.args.get("period", "30d")
    data = analytics_service.dashboard_summary(period)
    return success_response(data=data)


@analytics_bp.route("/revenue", methods=["GET"])
@require_permissions("analytics.view")
def revenue():
    group_by = request.args.get("group_by", "day")
    days = request.args.get("days", 30, type=int)
    data = analytics_service.revenue_by_period(group_by, days)
    return success_response(data=data)


@analytics_bp.route("/top-products", methods=["GET"])
@require_permissions("analytics.view")
def top_products():
    limit = request.args.get("limit", 10, type=int)
    days = request.args.get("days", 30, type=int)
    data = analytics_service.top_products(limit, days)
    return success_response(data=data)


@analytics_bp.route("/channels", methods=["GET"])
@require_permissions("analytics.view")
def channels():
    days = request.args.get("days", 30, type=int)
    data = analytics_service.channel_breakdown(days)
    return success_response(data=data)


@analytics_bp.route("/social-agent", methods=["GET"])
@require_permissions("analytics.view")
def social_agent():
    days = request.args.get("days", 30, type=int)
    data = analytics_service.social_agent_stats(days)
    return success_response(data=data)
