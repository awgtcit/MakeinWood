"""
MakeinWood — Standard API Response Helpers
Consistent JSON envelope for all API responses.
"""
import uuid
from datetime import datetime, timezone
from flask import jsonify, g, request


def success_response(data=None, message: str = None, status_code: int = 200, meta: dict = None):
    """
    Build a standard success response.
    
    Envelope:
    {
        "success": true,
        "data": {...},
        "message": "...",
        "meta": { "request_id": "...", "timestamp": "..." }
    }
    """
    response = {
        "success": True,
        "data": data,
        "message": message,
        "meta": _build_meta(meta),
    }
    return jsonify(response), status_code


def error_response(
    message: str,
    error_code: str = "ERROR",
    status_code: int = 400,
    details: dict = None,
    errors: dict = None,
):
    """
    Build a standard error response.
    
    Envelope:
    {
        "success": false,
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Invalid input.",
            "details": {...},
            "errors": {...}
        },
        "meta": { "request_id": "...", "timestamp": "..." }
    }
    """
    response = {
        "success": False,
        "error": {
            "code": error_code,
            "message": message,
            "details": details,
            "errors": errors,
        },
        "meta": _build_meta(),
    }
    return jsonify(response), status_code


def paginated_response(data: list, total: int, page: int, limit: int, **kwargs):
    """Build a paginated response."""
    total_pages = (total + limit - 1) // limit if limit > 0 else 0
    meta = {
        "pagination": {
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        }
    }
    return success_response(data=data, meta=meta, **kwargs)


def _build_meta(extra: dict = None) -> dict:
    """Build meta object with request_id and timestamp."""
    meta = {
        "request_id": getattr(g, "request_id", str(uuid.uuid4())),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if extra:
        meta.update(extra)
    return meta
