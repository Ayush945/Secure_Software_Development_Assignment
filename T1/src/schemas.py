"""Request validation (mitigation: strict schema validation of all input).

Pydantic ignores unknown fields by default, so a "role" sent to /register has no effect.
"""
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    # No "@" or spaces, so a username can never be mistaken for an email address.
    username: str = Field(min_length=1, max_length=64, pattern=r"^[^@\s]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)