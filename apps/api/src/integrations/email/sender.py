from typing import Protocol

from src.integrations.email.dtos import EmailMessageDto


class EmailSender(Protocol):
    async def send(self, message: EmailMessageDto) -> None:
        """Hand the message to the provider, or raise `EmailDeliveryError`."""
