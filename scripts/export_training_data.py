"""Export an anonymised training set to CSV.

Only trips whose owner's latest `model_training` consent is granted and that
have a recorded outcome. No user id, PNR hash or exact dates are exported.
Usage: python -m scripts.export_training_data out.csv
"""
import csv
import sys
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Consent, Observation, Outcome, Trip


def main(path: str):
    with SessionLocal() as db, open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["train_number", "train_type", "cls", "quota", "demand", "journey_month",
                    "days_before_first_obs", "first_wl", "last_wl", "n_obs", "final_status"])
        for t, o in db.execute(select(Trip, Outcome).join(Outcome, Outcome.trip_id == Trip.id)):
            c = db.scalar(select(Consent).where(Consent.user_id == t.user_id, Consent.purpose == "model_training").order_by(Consent.id.desc()))
            if not (c and c.granted):
                continue
            obs = db.scalars(select(Observation).where(Observation.trip_id == t.id).order_by(Observation.id)).all()
            w.writerow([t.train_number, t.train_type, t.cls, t.quota, t.demand, t.journey_date.strftime("%Y-%m"),
                        max(0, (t.journey_date - obs[0].observed_at.date()).days), obs[0].wl_position,
                        obs[-1].wl_position, len(obs), o.final_status])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "training.csv")
