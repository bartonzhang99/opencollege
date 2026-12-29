from src.shared.errors import DomainError


class AuthError(DomainError):
    pass


class DuplicateEmailError(AuthError):
    def __init__(self) -> None:
        super().__init__(409, "An account with this email already exists")


class InvalidEmailCodeError(AuthError):
    def __init__(self) -> None:
        super().__init__(400, "Invalid or expired code")


class TooManyEmailCodesError(AuthError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            429,
            "Too many codes requested. Retry later.",
            headers={"Retry-After": str(retry_after_seconds)},
        )


class EmailNotSentError(AuthError):
    def __init__(self) -> None:
        super().__init__(503, "The email could not be sent. Retry later.")
