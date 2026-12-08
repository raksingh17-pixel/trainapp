from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .. import config, security, sms
from ..db import get_db
from ..models import User
from ..schemas import OtpRequest, OtpVerify

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/request-otp")
def request_otp(body: OtpRequest):
    otp = security.make_otp(body.phone)
    if config.DEV_OTP:
        return {"sent": True, "dev_otp": otp}
    if not sms.send_otp(body.phone, otp):
        raise HTTPException(503, "Sign-in by SMS isn't set up yet.")
    return {"sent": True}


@router.post("/verify")
def verify(body: OtpVerify, db: Session = Depends(get_db)):
    if not security.check_otp(body.phone, body.otp):
        raise HTTPException(400, "Wrong or expired code. Request a new one.")
    user = db.scalar(select(User).where(User.phone == body.phone))
    if not user:
        user = User(phone=body.phone)
        db.add(user)
        db.commit()
    return {"token": security.make_token(user.id)}
