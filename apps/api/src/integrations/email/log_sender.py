import logging

from src.integrations.email.dtos import EmailMessageDto

logger = logging.getLogger(__name__)


class LogEmailSender:
    """For local development only: prints each email, including its code, instead of sending it."""

    async def send(self, message: EmailMessageDto) -> None:
        logger.warning("Email not sent, RESEND_API_KEY is unset.\nTo: %s\n%s", message.to, message.text)
