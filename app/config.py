import os
import re

ENV = os.getenv("ENV", "dev")
# Hosts hand out postgres:// or postgresql:// URLs; we use the psycopg 3 driver.
DATABASE_URL = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", os.getenv("DATABASE_URL", "sqlite:///./waitlist.db"))
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
PNR_SALT = os.getenv("PNR_SALT", "dev-salt-change-me")
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "43200"))  # 30 days
OTP_MINUTES = 5
# DEV_OTP returns the login code in the API response. Private testing ONLY:
# with it on, anyone can sign in as any phone number.
DEV_OTP = ENV == "dev" or os.getenv("DEV_OTP", "").lower() in ("1", "true", "yes")

if ENV != "dev" and ("change-me" in SECRET_KEY or "change-me" in PNR_SALT):
    raise RuntimeError("Set SECRET_KEY and PNR_SALT outside dev")
