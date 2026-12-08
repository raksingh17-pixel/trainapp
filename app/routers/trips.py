from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import current_user
from ..estimator import detect_type, estimate
from ..models import Observation, Outcome, Trip, User
from ..schemas import ObservationIn, OutcomeIn, TripIn
from ..security import hash_pnr

router = APIRouter(prefix="/trips", tags=["trips"])


def latest_pos(db: Session, trip_id: int) -> int:
    obs = db.scalar(select(Observation).where(Observation.trip_id == trip_id).order_by(Observation.id.desc()))
    return obs.wl_position if obs else 0


def out(db: Session, t: Trip) -> dict:
    pos = latest_pos(db, t.id)
    days = max(0, (t.journey_date - date.today()).days)
    o = db.scalar(select(Outcome).where(Outcome.trip_id == t.id))
    return {
        "id": t.id, "train_number": t.train_number, "train_name": t.train_name,
        "journey_date": t.journey_date.isoformat(), "cls": t.cls, "quota": t.quota,
        "train_type": t.train_type, "demand": t.demand, "boarding": t.boarding,
        "destination": t.destination, "wl_position": pos,
        "outcome": o.final_status if o else None,
        "estimate": estimate(t.cls, t.quota, t.train_type, pos, days, t.demand),
    }


def own(db: Session, user: User, trip_id: int) -> Trip:
    t = db.get(Trip, trip_id)
    if not t or t.user_id != user.id:
        raise HTTPException(404, "Trip not found")
    return t


@router.post("", status_code=201)
def create(b: TripIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = Trip(
        user_id=user.id, train_number=b.train_number, train_name=b.train_name,
        journey_date=b.journey_date, cls=b.cls, quota=b.quota, demand=b.demand,
        train_type=b.train_type or detect_type(f"{b.train_number or ''} {b.train_name}"),
        boarding=b.boarding, destination=b.destination,
        pnr_hash=hash_pnr(b.pnr) if b.pnr else None,
    )
    db.add(t)
    db.flush()
    db.add(Observation(trip_id=t.id, wl_position=b.wl_position, source="user"))
    db.commit()
    return out(db, t)


@router.get("")
def list_trips(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Trip).where(Trip.user_id == user.id).order_by(Trip.journey_date)).all()
    return [out(db, t) for t in rows]


@router.get("/{trip_id}")
def get_trip(trip_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return out(db, own(db, user, trip_id))


@router.post("/{trip_id}/observations", status_code=201)
def add_observation(trip_id: int, b: ObservationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = own(db, user, trip_id)
    if b.wl_position != latest_pos(db, t.id):
        db.add(Observation(trip_id=t.id, wl_position=b.wl_position, source="user"))
        db.commit()
    return out(db, t)


@router.post("/{trip_id}/outcome")
def set_outcome(trip_id: int, b: OutcomeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = own(db, user, trip_id)
    o = db.scalar(select(Outcome).where(Outcome.trip_id == t.id))
    if o:
        o.final_status = b.final_status
    else:
        db.add(Outcome(trip_id=t.id, final_status=b.final_status))
    db.commit()
    return {"trip_id": t.id, "final_status": b.final_status}


@router.delete("/{trip_id}", status_code=204)
def delete(trip_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = own(db, user, trip_id)
    for model in (Observation, Outcome):
        for row in db.scalars(select(model).where(model.trip_id == t.id)):
            db.delete(row)
    db.delete(t)
    db.commit()
