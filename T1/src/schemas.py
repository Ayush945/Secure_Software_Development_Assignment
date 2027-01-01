"""Request validation (mitigation: strict schema validation of all input).

Pydantic ignores unknown fields by default, so a "role" sent to /register has no effect.
"""
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    # No "@" or spaces, so a username can never be mistaken for an email address.
    username: str = Field(min_length=1, max_length=64, pattern=r"^[^@\s]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class CreateEventRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(max_length=2000)
    date: datetime
    location: str = Field(min_length=1, max_length=200)
    seating_capacity: int = Field(strict=True, gt=0, le=1_000_000)
    price: float = Field(strict=True, ge=0, allow_inf_nan=False)

    @field_validator("date", mode="before")
    @classmethod
    def date_must_be_text(cls, value):
        if not isinstance(value, str) or "T" not in value:
            raise ValueError("date must be an ISO 8601 date and time")
        return value

    @field_validator("date")
    @classmethod
    def to_local_time(cls, value):
        # The database stores times without a time zone.
        return value.astimezone().replace(tzinfo=None) if value.tzinfo else value


class PromoCodeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    discount_percent: int = Field(strict=True, ge=1, le=100)


class PurchaseRequest(BaseModel):
    promo_code: str | None = Field(default=None, max_length=64)



class TransferRequest(BaseModel):
    recipient: str = Field(min_length=1, max_length=254)