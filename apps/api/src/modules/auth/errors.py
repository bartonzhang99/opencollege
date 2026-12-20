class AuthError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class DuplicateEmailError(AuthError):
    def __init__(self) -> None:
        super().__init__(409, "An account with this email already exists")
