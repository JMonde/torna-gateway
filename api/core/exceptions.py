"""Custom exceptions for the application."""

from typing import Any, Optional, Dict


class APIException(Exception):
    """Base API exception."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_type: str = "api_error",
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        self.details = details or {}
        super().__init__(self.message)


class AuthenticationException(APIException):
    """Authentication failed."""

    def __init__(
        self,
        message: str = "Authentication failed",
        status_code: int = 401,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="authentication_error",
            details=details,
        )


class AuthorizationException(APIException):
    """Authorization failed."""

    def __init__(
        self,
        message: str = "Not authorized",
        status_code: int = 403,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="authorization_error",
            details=details,
        )


class NotFoundException(APIException):
    """Resource not found."""

    def __init__(
        self,
        message: str = "Resource not found",
        status_code: int = 404,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="not_found_error",
            details=details,
        )


class ValidationException(APIException):
    """Validation failed."""

    def __init__(
        self,
        message: str = "Validation failed",
        status_code: int = 400,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="validation_error",
            details=details,
        )


class RateLimitException(APIException):
    """Rate limit exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        status_code: int = 429,
        retry_after: int = 60,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="rate_limit_error",
            details={**(details or {}), "retry_after": retry_after},
        )


class InferenceException(APIException):
    """Inference failed."""

    def __init__(
        self,
        message: str = "Inference failed",
        status_code: int = 503,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="inference_error",
            details=details,
        )


class DuplicateException(APIException):
    """Duplicate resource."""

    def __init__(
        self,
        message: str = "Resource already exists",
        status_code: int = 409,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_type="duplicate_error",
            details=details,
        )
