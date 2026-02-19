"""
MakeinWood — Order Controllers
REST endpoints for orders (admin + customer).
"""
from flask import Blueprint, request, g
from orders.services import OrderService
from auth.decorators import require_auth, require_permissions
from common.validators import validate_request, PaginationSchema
from common.responses import success_response, paginated_response

# ── Customer ──
orders_bp = Blueprint("orders", __name__, url_prefix="/api/v1/orders")
order_service = OrderService()


@orders_bp.route("/me", methods=["GET"])
@require_auth
def my_orders():
    """List current customer's orders."""
    pagination = validate_request(PaginationSchema, request.args.to_dict())
    result = order_service.list_orders(
        page=pagination["page"],
        limit=pagination["limit"],
        customer_id=g.current_user_id,
    )
    return paginated_response(data=result["items"], total=result["total"],
                              page=result["page"], limit=result["limit"])


@orders_bp.route("/<order_id>", methods=["GET"])
@require_auth
def get_order(order_id):
    """Get order details (owns order only)."""
    order = order_service.get_order(order_id)
    if str(order["customer_id"]) != g.current_user_id:
        from common.exceptions import AuthorizationError
        raise AuthorizationError()
    return success_response(data=order)


# ── Admin ──
admin_orders_bp = Blueprint("admin_orders", __name__, url_prefix="/api/v1/admin/orders")


@admin_orders_bp.route("", methods=["GET"])
@require_permissions("orders.view")
def admin_list_orders():
    """List all orders (admin)."""
    pagination = validate_request(PaginationSchema, request.args.to_dict())
    result = order_service.list_orders(
        page=pagination["page"],
        limit=pagination["limit"],
        status=request.args.get("status"),
        channel=request.args.get("channel"),
    )
    return paginated_response(data=result["items"], total=result["total"],
                              page=result["page"], limit=result["limit"])


@admin_orders_bp.route("/<order_id>", methods=["GET"])
@require_permissions("orders.view")
def admin_get_order(order_id):
    """Get order details (admin)."""
    order = order_service.get_order(order_id)
    return success_response(data=order)


@admin_orders_bp.route("/<order_id>/status", methods=["PATCH"])
@require_permissions("orders.edit")
def admin_update_status(order_id):
    """Update order status."""
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if not status:
        from common.exceptions import ValidationError
        raise ValidationError("Status is required.")
    order = order_service.update_order_status(order_id, status, g.current_user_id)
    return success_response(data=order, message=f"Order status updated to '{status}'.")


@admin_orders_bp.route("/<order_id>/fulfill", methods=["POST"])
@require_permissions("orders.edit")
def admin_fulfill_order(order_id):
    """Fulfill (ship) an order."""
    data = request.get_json(silent=True) or {}
    order = order_service.fulfill_order(
        order_id,
        tracking_number=data.get("tracking_number", ""),
        carrier=data.get("carrier", ""),
        actor_id=g.current_user_id,
    )
    return success_response(data=order, message="Order fulfilled.")
