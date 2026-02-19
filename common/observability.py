"""
MakeinWood — Observability
Structured logging, request tracing, and metrics.
"""
import uuid
import time
import structlog
from flask import g, request


def setup_logging(app=None):
    """Configure structured JSON logging.
    
    Args:
        app: Optional Flask app. Uses app.debug to choose renderer.
    """
    debug = getattr(app, 'debug', False) if app else False
    renderer = structlog.dev.ConsoleRenderer() if debug else structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(0),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def request_id_middleware(app):
    """Middleware to attach a unique request_id to every request."""

    @app.before_request
    def attach_request_id():
        g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        g.request_start_time = time.time()
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=g.request_id)

    @app.after_request
    def log_request(response):
        duration = time.time() - getattr(g, "request_start_time", time.time())
        logger = structlog.get_logger("http")
        logger.info(
            "request_completed",
            method=request.method,
            path=request.path,
            status=response.status_code,
            duration_ms=round(duration * 1000, 2),
            ip=request.remote_addr,
            user_id=getattr(g, "current_user_id", None),
        )
        response.headers["X-Request-ID"] = getattr(g, "request_id", "")
        return response
