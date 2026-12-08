from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import current_user
from ..models import Consent, Observation, Outcome, Trip, User
from ..schemas import ConsentIn

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/consent")
def get_consent(user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.scalar(select(Consent).where(Consent.user_id == user.id, Consent.purpose == "model_training").order_by(Consent.id.desc()))
    return {"purpose": "model_training", "granted": bool(c and c.granted)}


@router.post("/consent")
def set_consent(b: ConsentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(Consent(user_id=user.id, purpose=b.purpose, granted=b.granted))
    db.commit()
    return {"purpose": b.purpose, "granted": b.granted}


@router.delete("", status_code=204)
def delete_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Erase the user and everything linked to them."""
    for t in db.scalars(select(Trip).where(Trip.user_id == user.id)).all():
        for model in (Observation, Outcome):
            for row in db.scalars(select(model).where(model.trip_id == t.id)):
                db.delete(row)
        db.delete(t)
    for c in db.scalars(select(Consent).where(Consent.user_id == user.id)):
        db.delete(c)
    db.delete(user)
    db.commit()
