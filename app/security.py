import hashlib
import hmac
import random
import time
from datetime import datetime, timedelta, timezone

import jwt
from . import config

# Dev-only OTP store. In production use Redis with expiry + an SMS provider,
# and add rate limits per phone and per IP.
_otps: dict[str, tuple[str, float]] = {}


def make_otp(phone: str) -> str:
    otp = f"{random.SystemRandom().randrange(10**6):06d}"
    _otps[phone] = (otp, time.time() + config.OTP_MINUTES * 60)
    return otp


def check_otp(phone: str, otp: str) -> bool:
    rec = _otps.get(phone)
    if not rec or rec[1] < time.time() or not hmac.compare_digest(rec[0], otp):
        return False
    del _otps[phone]
    return True


def make_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=config.TOKEN_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": exp}, config.SECRET_KEY, algorithm="HS256")


def read_token(token: str) -> int | None:
    try:
        return int(jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])["sub"])
    except Exception:
        return None


def hash_pnr(pnr: str) -> str:
    return hmac.new(config.PNR_SALT.encode(), pnr.encode(), hashlib.sha256).hexdigest()
