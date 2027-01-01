from dataclasses import dataclass


@dataclass(frozen=True)
class EmailMessageDto:
    to: str
    subject: str
    text: str
    html: str
