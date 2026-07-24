"""
MakeinWood — Bookings Repository + Service + Controllers
Handles service bookings for CNC, carpentry, restoration, etc.
"""
import uuid
import structlog
from flask import Blueprint, request, g
from common.transaction import TransactionManager, ReadOnlyConnection
from common.pagination import paginate_query, get_count_query
from common.responses import success_response, paginated_response
from common.exceptions import NotFoundError, ValidationError, BusinessRuleViolation
from common.audit import audit_log
from auth.decorators import require_auth, require_permissions

logger = structlog.get_logger(__name__)


# ──────────────────────────────────────────────
# Repository
# ──────────────────────────────────────────────

class BookingRepository:
    def find_all(self, page=1, per_page=20, filters=None):
        filters = filters or {}
        base = "FROM bookings b JOIN users u ON b.customer_id = u.id JOIN services s ON b.service_id = s.id WHERE 1=1"
        params = []

        if filters.get("customer_id"):
            base += " AND b.customer_id = ?"
            params.append(filters["customer_id"])
        if filters.get("status"):
            base += " AND b.status = ?"
            params.append(filters["status"])
        if filters.get("service_id"):
            base += " AND b.service_id = ?"
            params.append(filters["service_id"])

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) {base}", params)
            total = cursor.fetchone()[0]

            select = f"""
                SELECT b.*, u.full_name AS customer_name, s.name AS service_name
                {base} ORDER BY b.booking_date DESC
            """
            select = paginate_query(select, page, per_page)
            cursor.execute(select, params)
            columns = [desc[0] for desc in cursor.description]
            items = [dict(zip(columns, row)) for row in cursor.fetchall()]

        return {"data": items, "total": total, "page": page, "limit": per_page}

    def find_by_id(self, booking_id):
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT b.*, u.full_name AS customer_name, u.email AS customer_email,
                       s.name AS service_name, s.duration_minutes
                FROM bookings b
                JOIN users u ON b.customer_id = u.id
                JOIN services s ON b.service_id = s.id
                WHERE b.id = ?
                """,
                (booking_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))

    def create(self, data, cursor):
        booking_id = str(uuid.uuid4())
        cursor.execute(
            """
            INSERT INTO bookings (id, customer_id, service_id, booking_date, booking_time,
                                  duration_minutes, status, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, GETUTCDATE(), GETUTCDATE())
            """,
            (
                booking_id, data["customer_id"], data["service_id"],
                data["booking_date"], data["booking_time"],
                data.get("duration_minutes", 60), data.get("notes", ""),
            ),
        )
        return booking_id

    def update_status(self, booking_id, status, cursor):
        cursor.execute(
            "UPDATE bookings SET status = ?, updated_at = GETUTCDATE() WHERE id = ?",
            (status, booking_id),
        )

    def find_all_services(self):
        """Return all active bookable services."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, description, price, duration_minutes "
                "FROM services WHERE is_active = 1 ORDER BY name"
            )
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def check_availability(self, service_id, date, time):
        """Check if the slot is available (no overlapping bookings)."""
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT COUNT(*) FROM bookings
                WHERE service_id = ? AND booking_date = ? AND booking_time = ?
                AND status NOT IN ('cancelled', 'no_show')
                """,
                (service_id, date, time),
            )
            return cursor.fetchone()[0] == 0


# ──────────────────────────────────────────────
# Service
# ──────────────────────────────────────────────

class BookingService:
    def __init__(self):
        self.repo = BookingRepository()

    def list_services(self):
        return self.repo.find_all_services()

    def list_bookings(self, page=1, per_page=20, filters=None):
        return self.repo.find_all(page, per_page, filters)

    def get_booking(self, booking_id):
        booking = self.repo.find_by_id(booking_id)
        if not booking:
            raise NotFoundError("Booking")
        return booking

    def create_booking(self, data, customer_id):
        data["customer_id"] = customer_id
        # Check availability
        if not self.repo.check_availability(data["service_id"], data["booking_date"], data["booking_time"]):
            raise BusinessRuleViolation("This time slot is not available.")

        with TransactionManager() as txn:
            cursor = txn.cursor()
            booking_id = self.repo.create(data, cursor)
            txn.commit()

        audit_log("booking.created", resource_type="booking", resource_id=booking_id,
                  details={"service_id": data["service_id"], "date": data["booking_date"]},
                  actor_id=customer_id)
        return self.repo.find_by_id(booking_id)

    def update_booking_status(self, booking_id, status, actor_id):
        valid = {"pending", "confirmed", "in_progress", "completed", "cancelled", "no_show"}
        if status not in valid:
            raise ValidationError(f"Invalid status. Must be one of: {', '.join(valid)}")

        with TransactionManager() as txn:
            cursor = txn.cursor()
            self.repo.update_status(booking_id, status, cursor)
            txn.commit()

        audit_log("booking.status_updated", resource_type="booking", resource_id=booking_id,
                  details={"new_status": status}, actor_id=actor_id)

    def get_available_slots(self, service_id, date):
        """Return available time slots for a service on a given date."""
        # Generate standard slots (9am–6pm, 1-hour intervals)
        all_slots = [f"{h:02d}:00" for h in range(9, 18)]
        available = []
        for slot in all_slots:
            if self.repo.check_availability(service_id, date, slot):
                available.append(slot)
        return available


# ──────────────────────────────────────────────
# Controllers
# ──────────────────────────────────────────────

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/v1/bookings")
admin_bookings_bp = Blueprint("admin_bookings", __name__, url_prefix="/api/v1/admin/bookings")
booking_service = BookingService()


@bookings_bp.route("/services", methods=["GET"])
def list_services():
    """Public: list all active bookable services."""
    items = booking_service.list_services()
    return success_response(data=items)


@bookings_bp.route("/services/<service_id>/slots", methods=["GET"])
def get_available_slots(service_id):
    """Public: get available time slots for a service on a date."""
    date = request.args.get("date")
    if not date:
        raise ValidationError("Date query parameter is required (YYYY-MM-DD).")
    slots = booking_service.get_available_slots(service_id, date)
    return success_response(data={"slots": slots, "date": date})


@bookings_bp.route("", methods=["POST"])
@require_auth
def create_booking():
    """Customer: create a booking."""
    data = request.get_json(silent=True) or {}
    booking = booking_service.create_booking(data, g.current_user_id)
    return success_response(data=booking, message="Booking created.", status_code=201)


@bookings_bp.route("/my", methods=["GET"])
@require_auth
def my_bookings():
    """Customer: list my bookings."""
    page = request.args.get("page", 1, type=int)
    result = booking_service.list_bookings(page=page, filters={"customer_id": g.current_user_id})
    return paginated_response(**result)


@admin_bookings_bp.route("", methods=["GET"])
@require_permissions("bookings.view")
def list_all_bookings():
    """Admin: list all bookings."""
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status")
    filters = {}
    if status:
        filters["status"] = status
    result = booking_service.list_bookings(page=page, filters=filters)
    return paginated_response(**result)


@admin_bookings_bp.route("/<booking_id>", methods=["GET"])
@require_permissions("bookings.view")
def get_booking(booking_id):
    """Admin: get booking details."""
    booking = booking_service.get_booking(booking_id)
    return success_response(data=booking)


@admin_bookings_bp.route("/<booking_id>/status", methods=["PATCH"])
@require_permissions("bookings.update")
def update_booking_status(booking_id):
    """Admin: update booking status."""
    data = request.get_json(silent=True) or {}
    booking_service.update_booking_status(booking_id, data["status"], g.current_user_id)
    return success_response(message="Booking status updated.")
