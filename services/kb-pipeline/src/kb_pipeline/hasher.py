import hashlib


def content_hash(body: str) -> str:
    normalized = " ".join(body.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def diff_status(previous_hash: str | None, current_hash: str | None, errored: bool) -> str:
    if errored or current_hash is None:
        return "error"
    if previous_hash is None:
        return "new"
    if previous_hash == current_hash:
        return "unchanged"
    return "changed"
