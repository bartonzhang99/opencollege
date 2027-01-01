"""The text of the emails that carry a code."""

from src.integrations.email.dtos import EmailMessageDto
from src.modules.auth.dtos.email_code import EmailCodePurpose
from src.modules.auth.dtos.user import PreferredLocale

_SUBJECTS: dict[EmailCodePurpose, dict[PreferredLocale, str]] = {
    "verify_email": {
        "en": "{code} is your OpenCollege confirmation code",
        "zh-Hans": "{code} 是你的 OpenCollege 邮箱验证码",
    },
    "reset_password": {
        "en": "{code} is your OpenCollege password reset code",
        "zh-Hans": "{code} 是你的 OpenCollege 密码重置验证码",
    },
}
_INTROS: dict[EmailCodePurpose, dict[PreferredLocale, str]] = {
    "verify_email": {
        "en": "Enter this code in OpenCollege to confirm your email:",
        "zh-Hans": "请在 OpenCollege 中输入以下验证码，确认你的邮箱：",
    },
    "reset_password": {
        "en": "Enter this code in OpenCollege to choose a new password:",
        "zh-Hans": "请在 OpenCollege 中输入以下验证码，设置新密码：",
    },
}
_NOTES: dict[PreferredLocale, str] = {
    "en": "It works for {minutes} minutes. If you didn't ask for it, ignore this email and don't share the code.",
    "zh-Hans": "验证码 {minutes} 分钟内有效。如果不是你本人操作，请忽略这封邮件，不要把验证码告诉任何人。",
}


def build_code_email(
    *, to: str, code: str, purpose: EmailCodePurpose, locale: PreferredLocale, minutes: int
) -> EmailMessageDto:
    intro = _INTROS[purpose][locale]
    note = _NOTES[locale].format(minutes=minutes)
    return EmailMessageDto(
        to=to,
        subject=_SUBJECTS[purpose][locale].format(code=code),
        text=f"{intro}\n\n{code}\n\n{note}\n",
        html=(
            f'<html lang="{locale}"><body style="font-family:sans-serif;font-size:16px;line-height:1.6">'
            f"<p>{intro}</p>"
            f'<p style="font-size:32px;font-weight:bold;letter-spacing:6px">{code}</p>'
            f"<p>{note}</p></body></html>"
        ),
    )
