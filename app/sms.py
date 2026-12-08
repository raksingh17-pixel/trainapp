import logging

log = logging.getLogger(__name__)


def send_otp(phone: str, otp: str) -> bool:
    """Send the login code by SMS and return True on success.

    Wire your provider here. In India, transactional SMS needs a DLT-registered
    sender and template, so check your provider's requirements first.
    Never log the code or the full phone number.
    """
    log.warning("No SMS provider configured; login code not sent")
    return False
