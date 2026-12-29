import httpx

from src.integrations.email.dtos import EmailMessageDto
from src.integrations.email.exceptions import EmailDeliveryError

TIMEOUT_SECONDS = 10


class ResendEmailWrapper:
    """Sends over HTTPS, because Render's free plan blocks the SMTP ports."""

    def __init__(self, *, api_key: str, sender: str, base_url: str) -> None:
        self._api_key = api_key.strip()
        self._sender = sender.strip()
        self._base_url = base_url.rstrip("/")

    async def send(self, message: EmailMessageDto) -> None:
        if not self._api_key or not self._sender:
            raise EmailDeliveryError(
                "set RESEND_API_KEY and EMAIL_FROM, or EMAIL_LOG_WITHOUT_KEY=true for local development"
            )
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                response = await client.post(
                    f"{self._base_url}/emails",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "from": self._sender,
                        "to": [message.to],
                        "subject": message.subject,
                        "text": message.text,
                        "html": message.html,
                    },
                )
        except httpx.HTTPError as error:
            raise EmailDeliveryError(f"Resend could not be reached: {type(error).__name__}") from error
        if not response.is_success:
            raise EmailDeliveryError(f"Resend answered {response.status_code} ({_error_name(response)})")


def _error_name(response: httpx.Response) -> str:
    """Resend names each error, such as `daily_quota_exceeded`."""
    try:
        body = response.json()
    except ValueError:
        return "no details"
    name = body.get("name") if isinstance(body, dict) else None
    return name if isinstance(name, str) else "no details"
