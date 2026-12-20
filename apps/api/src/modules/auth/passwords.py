import bcrypt

_DUMMY_HASH = bcrypt.hashpw(b"opencollege-timing-dummy", bcrypt.gensalt(rounds=12))


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    candidate = password_hash.encode("utf-8") if password_hash else _DUMMY_HASH
    try:
        matched = bcrypt.checkpw(password.encode("utf-8"), candidate)
    except ValueError:
        bcrypt.checkpw(password.encode("utf-8"), _DUMMY_HASH)
        return False
    if password_hash is None:
        return False
    return matched
