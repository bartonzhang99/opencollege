class DataPlatformError(Exception):
    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class DataQualityError(DataPlatformError):
    """The candidate release failed its quality gates and must not be served."""

    def __init__(self, *, version_tag: str, content_hash: str, claim_count: int, flags: list[str]) -> None:
        super().__init__("Quality gates blocked Gold publication: " + "; ".join(flags), 409)
        self.version_tag = version_tag
        self.content_hash = content_hash
        self.claim_count = claim_count
        self.flags = flags
