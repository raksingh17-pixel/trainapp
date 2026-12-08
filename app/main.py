import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select

from .db import Base, SessionLocal, engine
from .models import Train
from .routers import auth, me, public, trips


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)  # use Alembic migrations before production
    with SessionLocal() as db:
        if not db.scalar(select(func.count()).select_from(Train)):
            data = json.loads((Path(__file__).parent.parent / "data" / "trains.json").read_text(encoding="utf-8"))
            db.add_all(Train(number=t["number"], name=t["name"], type=t["type"], from_station=t["from"], to_station=t["to"]) for t in data)
            db.commit()
    yield


app = FastAPI(title="Waitlist Watch API", lifespan=lifespan)
for r in (auth.router, public.router, trips.router, me.router):
    app.include_router(r)


@app.get("/health")
def health():
    return {"ok": True}


# Serve the web UI last so API routes win. Open http://localhost:8000/
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "static", html=True), name="ui")
