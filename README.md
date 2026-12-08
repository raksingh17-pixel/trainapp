# Waitlist Watch API

FastAPI backend for the Waitlist Watch app: accounts, saved trips, waitlist observations,
confirmation estimates, consent, and an anonymised training-data export.

It does not log in to IRCTC, store IRCTC credentials, or book tickets.

## Run

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # then export the variables, or use your process manager
    uvicorn app.main:app --reload
    pytest

The web app is served at http://localhost:8000/ (files in `static/`). API docs at http://localhost:8000/docs. Default DB is SQLite; set DATABASE_URL for Postgres.

## Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | /auth/request-otp, /auth/verify | Phone OTP login (dev returns the OTP; wire an SMS provider) |
| POST | /estimate | Public. Class, quota, WL position, days, optional train text |
| GET | /trains/search?q= | Train number or name suggestions |
| POST/GET | /trips, /trips/{id} | Create (PNR is hashed, never stored) and read |
| POST | /trips/{id}/observations | Record a new WL position |
| POST | /trips/{id}/outcome | Final status: confirmed, rac, waitlisted, cancelled |
| GET/POST | /me/consent | Opt in or out of model training |
| DELETE | /me | Erase the account and all linked data |

## Data rules

- Never store passenger names, ages, IRCTC passwords, or raw PNRs (HMAC-SHA256 with PNR_SALT).
- Training export includes only trips with a recorded outcome whose owner currently consents.
  Run `python -m scripts.export_training_data out.csv`.
- Check DPDP Act obligations (notice, consent, retention, erasure) with a lawyer before launch.

## Before production

- Alembic migrations instead of create_all; Postgres; backups.
- Real SMS OTP via Redis with expiry, plus rate limits per phone and IP.
- Set SECRET_KEY and PNR_SALT (the app refuses to start without them when ENV is not dev).
- Train data comes from an older open dataset; refresh it from a source you are licensed to use.
- Replace `app/estimator.py` with a calibrated model once outcomes accumulate; keep it as the fallback.
