from src.shared.errors import DomainError


class AuthError(DomainError):
    pass


class DuplicateEmailError(AuthError):
    def __init__(self) -> None:
        super().__init__(409, "An account with this email already exists")
