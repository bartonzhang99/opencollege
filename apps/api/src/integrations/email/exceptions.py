class EmailDeliveryError(Exception):
    """The email was not accepted for delivery. The message never contains the email's content."""
