class AppError(Exception):
    """Base application error carrying an HTTP status code."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404)


class BadRequestError(AppError):
    """Raised for invalid user input or unsupported file uploads."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=400)


class ExternalServiceError(AppError):
    """Raised when an upstream LLM or database call fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=502)
