from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field

Cls = Literal["SL", "3A", "3E", "2A", "1A", "CC"]
Quota = Literal["GNWL", "PQWL", "RLWL", "TQWL", "RAC"]
TType = Literal["rajdhani", "shatabdi", "superfast", "mail", "other"]
Demand = Literal["high", "normal", "low"]
Status = Literal["confirmed", "rac", "waitlisted", "cancelled"]


class OtpRequest(BaseModel):
    phone: str = Field(pattern=r"^\+?\d{10,13}$")


class OtpVerify(OtpRequest):
    otp: str = Field(pattern=r"^\d{6}$")


class EstimateIn(BaseModel):
    cls: Cls
    quota: Quota
    wl_position: int = Field(ge=0, le=500)
    days_to_departure: int = Field(ge=0, le=120)
    train: Optional[str] = Field(default=None, max_length=120)  # number or name, used to detect type
    train_type: Optional[TType] = None
    demand: Demand = "normal"
    peak: bool = False


class TripIn(BaseModel):
    train_number: Optional[str] = Field(default=None, pattern=r"^\d{5}$")
    train_name: str = Field(min_length=1, max_length=120)
    journey_date: date
    cls: Cls
    quota: Quota
    wl_position: int = Field(ge=0, le=500)
    train_type: Optional[TType] = None
    demand: Demand = "normal"
    boarding: Optional[str] = Field(default=None, max_length=80)
    destination: Optional[str] = Field(default=None, max_length=80)
    pnr: Optional[str] = Field(default=None, pattern=r"^\d{10}$")  # hashed on arrival, never stored


class ObservationIn(BaseModel):
    wl_position: int = Field(ge=0, le=500)


class OutcomeIn(BaseModel):
    final_status: Status


class ConsentIn(BaseModel):
    purpose: Literal["model_training"] = "model_training"
    granted: bool
