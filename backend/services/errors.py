class ServiceError(Exception):
    """Base class for business-rule errors. Routes map these to HTTP responses."""

    status_code = 400
    code = "service_error"

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code


class NotFoundError(ServiceError):
    status_code = 404
    code = "not_found"


class ConflictError(ServiceError):
    status_code = 409
    code = "conflict"


class ForbiddenError(ServiceError):
    status_code = 403
    code = "forbidden"


class BusinessRuleError(ServiceError):
    """A well-formed request that violates a business rule (e.g. insufficient funds)."""

    status_code = 422
    code = "business_rule_violation"
