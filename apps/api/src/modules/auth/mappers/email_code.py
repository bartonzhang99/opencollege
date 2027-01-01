from typing import cast

from src.modules.auth.dtos.email_code import EmailCodeDto, EmailCodePurpose
from src.modules.auth.models.email_code import EmailCode


def to_dto(entity: EmailCode) -> EmailCodeDto:
    return EmailCodeDto(
        id=entity.id,
        user_id=entity.user_id,
        purpose=cast(EmailCodePurpose, entity.purpose),
        code_hash=entity.code_hash,
        expires_at=entity.expires_at,
        attempts=entity.attempts,
        used_at=entity.used_at,
        created_at=entity.created_at,
    )


def to_entity(dto: EmailCodeDto) -> EmailCode:
    return EmailCode(
        id=dto.id,
        user_id=dto.user_id,
        purpose=dto.purpose,
        code_hash=dto.code_hash,
        expires_at=dto.expires_at,
        attempts=dto.attempts,
        used_at=dto.used_at,
        created_at=dto.created_at,
    )
