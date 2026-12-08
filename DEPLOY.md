# Deploying Waitlist Watch

The app is one Docker container (API plus web UI) and one Postgres database.
Checked against Render's docs in December 2026. Re-check plans and limits before you rely on them.

## 0. Before you start

1. Put the project in a GitHub repo (the `waitlist-backend` folder is the repo root).
2. Run it locally once: `pip install -r requirements.txt && pytest && uvicorn app.main:app`.
3. Read **Sign-in warning** below. It decides whether you can open the app to other people.

## Sign-in warning

Login uses an SMS code, and `app/sms.py` is a stub. Until you wire a provider:

- Set `DEV_OTP=true`. The API then returns the code in its response, so **anyone can sign in as any phone number**.
  Use this only for private testing, with no real users and no real PNRs.
- With `DEV_OTP` off and no provider, `/auth/request-otp` returns 503 and nobody can sign in.

To go live: implement `send_otp` in `app/sms.py` (India needs a DLT-registered sender and template),
add rate limits per phone and IP, store OTPs in Redis if you run more than one instance, then delete `DEV_OTP`.

## Option A: Render (Blueprint)

1. Push the repo to GitHub.
2. In Render: **New > Blueprint**, choose the repo. Render reads `render.yaml` and creates the web service and Postgres database.
3. `DATABASE_URL`, `SECRET_KEY` and `PNR_SALT` are filled in automatically. The app accepts Render's `postgresql://` URL.
4. Approve the plan and wait for the first deploy. The health check is `/health`.
5. Open the service URL: the web app is at `/`, API docs at `/docs`.

Free plan limits to know about:

- Free web services sleep after about 15 minutes without traffic, so the first request can take up to a minute.
- Free Postgres expires 30 days after creation, is 1 GB, and has no backups. Do not keep data you care about on it.
- Move both to paid plans before real users arrive, and turn on database backups.

## Option B: Railway

1. New project > **Deploy from GitHub repo**. Railway detects the `Dockerfile`.
2. Add a **PostgreSQL** database to the same project.
3. On the web service, set variables:
   - `ENV=prod`
   - `DATABASE_URL` = a reference to the Postgres service's connection URL (Railway's variable reference syntax)
   - `SECRET_KEY` and `PNR_SALT` = long random strings (`python -c "import secrets; print(secrets.token_urlsafe(48))"`)
   - `DEV_OTP=true` for private testing only
4. Under **Networking**, generate a public domain. The app listens on the `PORT` Railway provides.
5. Check current pricing and trial limits on Railway before choosing a plan; I did not verify them.

## Environment variables

| Name | Required | Notes |
|---|---|---|
| `ENV` | yes | `prod` on a server. Any value other than `dev` refuses to start with default secrets |
| `DATABASE_URL` | yes | Postgres URL. `postgres://` and `postgresql://` are converted automatically |
| `SECRET_KEY` | yes | Signs login tokens. Rotating it signs everyone out |
| `PNR_SALT` | yes | Salts PNR hashes. Keep it stable |
| `DEV_OTP` | no | Private testing only (see Sign-in warning) |
| `TOKEN_MINUTES` | no | Login lifetime, default 30 days |

## After the first deploy

1. `curl https://YOUR-URL/health` returns `{"ok":true}`.
2. Open `/`, try an estimate, search a train, sign in, add a trip.
3. In `/docs`, confirm `DELETE /me` works for a test account.
4. The train table fills from `data/trains.json` on first start.

## Before real users

- Real SMS sign-in, rate limits, and no `DEV_OTP`.
- Alembic migrations instead of automatic table creation, and a paid Postgres plan with backups.
- A custom domain with HTTPS (both hosts provide certificates).
- Error monitoring and logs. Never log OTPs, phone numbers or PNRs.
- A privacy notice, consent wording and a retention period reviewed against India's DPDP Act. Ask a lawyer.
- Refresh the train list from a source you are licensed to use.
- Run `python -m scripts.export_training_data` only for users who gave consent.
