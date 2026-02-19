"""
MakeinWood — Custom Exceptions
Centralized exception hierarchy for the application.
"""


class MakeInWoodError(Exception):
    """Base exception for all application errors."""
    status_code = 500
    error_code = "INTERNAL_ERROR"

    def __init__(self, message: str = "An internal error occurred.", details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(MakeInWoodError):
    """Invalid input data."""
    status_code = 400
    error_code = "VALIDATION_ERROR"

    def __init__(self, message: str = "Invalid input.", errors: dict = None):
        super().__init__(message, details={"errors": errors or {}})
        self.errors = errors or {}


class AuthenticationError(MakeInWoodError):
    """Authentication failed."""
    status_code = 401
    error_code = "AUTHENTICATION_ERROR"

    def __init__(self, message: str = "Authentication required."):
        super().__init__(message)


class AuthorizationError(MakeInWoodError):
    """Insufficient permissions."""
    status_code = 403
    error_code = "AUTHORIZATION_ERROR"

    def __init__(self, message: str = "You do not have permission to perform this action."):
        super().__init__(message)


class NotFoundError(MakeInWoodError):
    """Resource not found."""
    status_code = 404
    error_code = "NOT_FOUND"

    def __init__(self, resource: str = "Resource", identifier: str = None):
        msg = f"{resource} not found."
        if identifier:
            msg = f"{resource} '{identifier}' not found."
        super().__init__(msg)
        self.resource = resource


class ConflictError(MakeInWoodError):
    """Conflict with existing resource."""
    status_code = 409
    error_code = "CONFLICT"

    def __init__(self, message: str = "Resource conflict."):
        super().__init__(message)


class BusinessRuleViolation(MakeInWoodError):
    """Business rule was violated."""
    status_code = 422
    error_code = "BUSINESS_RULE_VIOLATION"

    def __init__(self, message: str, rule: str = None):
        super().__init__(message, details={"rule": rule})
        self.rule = rule


class RateLimitExceeded(MakeInWoodError):
    """Rate limit exceeded."""
    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"

    def __init__(self, message: str = "Too many requests. Please try again later."):
        super().__init__(message)


class PaymentError(MakeInWoodError):
    """Payment processing error."""
    status_code = 402
    error_code = "PAYMENT_ERROR"

    def __init__(self, message: str = "Payment processing failed.", gateway: str = None):
        super().__init__(message, details={"gateway": gateway})
        self.gateway = gateway


class ExternalServiceError(MakeInWoodError):
    """External service (API) failure."""
    status_code = 502
    error_code = "EXTERNAL_SERVICE_ERROR"

    def __init__(self, service: str, message: str = "External service unavailable."):
        super().__init__(message, details={"service": service})
        self.service = service


class IdempotencyConflict(MakeInWoodError):
    """Idempotency key already used."""
    status_code = 409
    error_code = "IDEMPOTENCY_CONFLICT"

    def __init__(self):
        super().__init__("This request has already been processed.")
