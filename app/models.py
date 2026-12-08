from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(16), unique=True)  # needed for OTP only
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Consent(Base):
    """Append-only log. The newest row per (user, purpose) is the current choice."""
    __tablename__ = "consents"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(32))
    granted: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Train(Base):
    __tablename__ = "trains"
    number: Mapped[str] = mapped_column(String(5), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(16))
    from_station: Mapped[str] = mapped_column(String(80))
    to_station: Mapped[str] = mapped_column(String(80))


class Trip(Base):
    __tablename__ = "trips"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    train_number: Mapped[str | None] = mapped_column(String(5), nullable=True)
    train_name: Mapped[str] = mapped_column(String(120))
    journey_date: Mapped[date] = mapped_column(Date)
    cls: Mapped[str] = mapped_column(String(2))
    quota: Mapped[str] = mapped_column(String(4))
    train_type: Mapped[str] = mapped_column(String(16))
    demand: Mapped[str] = mapped_column(String(8), default="normal")
    boarding: Mapped[str | None] = mapped_column(String(80), nullable=True)
    destination: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pnr_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)  # never the PNR itself
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Observation(Base):
    """One row each time the waitlist position is recorded."""
    __tablename__ = "observations"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    wl_position: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(16), default="user")  # user | api
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Outcome(Base):
    __tablename__ = "outcomes"
    __table_args__ = (UniqueConstraint("trip_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    final_status: Mapped[str] = mapped_column(String(12))  # confirmed | rac | waitlisted | cancelled
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
