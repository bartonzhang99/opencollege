class GoogleAuthNotConfiguredError(Exception):
    def __init__(self) -> None:
        super().__init__("Google sign-in is not configured")


class GoogleTokenVerificationError(Exception):
    def __init__(self) -> None:
        super().__init__("Invalid Google credential")
