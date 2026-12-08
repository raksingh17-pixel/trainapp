from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from ..db import get_db
from ..estimator import detect_type, estimate
from ..models import Train
from ..schemas import EstimateIn

router = APIRouter(tags=["public"])


@router.post("/estimate")
def get_estimate(b: EstimateIn):
    ttype = b.train_type or detect_type(b.train or "")
    return {"train_type": ttype, **estimate(b.cls, b.quota, ttype, b.wl_position, b.days_to_departure, b.demand, b.peak)}


@router.get("/trains/search")
def search_trains(q: str = Query(min_length=2, max_length=60), db: Session = Depends(get_db)):
    words = q.strip().split()
    stmt = select(Train)
    if q.strip().isdigit():
        stmt = stmt.where(Train.number.like(f"{q.strip()}%"))
    else:
        for w in words:
            like = f"%{w}%"
            stmt = stmt.where(or_(Train.name.ilike(like), Train.from_station.ilike(like), Train.to_station.ilike(like)))
    rows = db.scalars(stmt.order_by(Train.number).limit(6)).all()
    return [{"number": t.number, "name": t.name, "type": t.type, "from": t.from_station, "to": t.to_station} for t in rows]
