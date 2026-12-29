from src.shared.errors import DomainError


class DataPlatformError(DomainError):
    pass


class DataQualityError(DataPlatformError):
    """The candidate release failed its quality gates and must not be served."""

    def __init__(self, *, version_tag: str, content_hash: str, claim_count: int, flags: list[str]) -> None:
        super().__init__(409, "Quality gates blocked Gold publication: " + "; ".join(flags))
        self.version_tag = version_tag
        self.content_hash = content_hash
        self.claim_count = claim_count
        self.flags = flags
