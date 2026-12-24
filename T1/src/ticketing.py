"""Event Ticket Booking System, starter skeleton.

Each class docstring starts with the tm identifier of the DFD element it represents.
Do not rename these classes or change their identifiers. You may add attributes, methods and new classes.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, object_session, relationship

from database import Base
from security import hash_password, hash_token, new_token, verify_password


class User(Base):
    """tm.Store.Users"""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('attendee', 'organizer')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16))  # "attendee" or "organizer"

    def authenticate(self, password: str) -> str:
        """tm.Flow.session_record

        Return a new token, or raise ValueError if the password is wrong.
        """
        if not verify_password(password, self.password_hash):
            raise ValueError("wrong password")
        token = new_token()
        db = object_session(self)
        db.add(SessionToken(token_hash=hash_token(token), user_id=self.id,
                            expires_at=datetime.now() + timedelta(hours=2)))
        db.commit()
        return token

    def log_out(self, token_hash: str) -> None:
        """tm.Flow.token_removal"""
        db = object_session(self)
        db.delete(db.get(SessionToken, token_hash))
        db.commit()


class Organizer:
    """tm.Actor.Organizer"""

    def __init__(self, user: User, db: Any) -> None:
        self.user = user
        self.db = db


class Attendee:
    """tm.Actor.Attendee"""

    def __init__(self, user: User, db: Any) -> None:
        self.user = user
        self.db = db

    @classmethod
    def register_account(cls, db: Any, username: str, email: str, password: str) -> Attendee:
        """tm.Flow.new_account_record"""
        user = User(
            username=username,
            email=email.lower(),
            password_hash=hash_password(password),
            role="attendee",  # fixed here, never taken from the request
        )
        db.add(user)
        db.commit()
        return cls(user, db)

    @classmethod
    def browse_events(cls, db: Any, search_text: str = "") -> list[Event]: ...

    def purchase_ticket(self, event_id: int, promo_code: str | None = None) -> Ticket: ...

    def list_tickets(self) -> list[Ticket]: ...

    def view_ticket(self, ticket_id: int) -> Ticket: ...

    def transfer_ticket(self, ticket_id: int, recipient_username_or_email: str) -> Ticket: ...


class Event(Base):
    """tm.Store.Events"""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("seating_capacity > 0"),
        CheckConstraint("seats_left >= 0 AND seats_left <= seating_capacity"),
        CheckConstraint("price >= 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(2000))
    date: Mapped[datetime]
    location: Mapped[str] = mapped_column(String(200))
    seating_capacity: Mapped[int]
    seats_left: Mapped[int]
    price: Mapped[float]
    published: Mapped[bool] = mapped_column(default=False)
    organizer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    organizer: Mapped[User] = relationship()

    def reserve_seat(self) -> bool: ...
    
    def to_dict(self) -> dict:
        """The event object described in API.md."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "date": self.date.isoformat(),
            "location": self.location,
            "seating_capacity": self.seating_capacity,
            "seats_left": self.seats_left,
            "price": self.price,
            "published": self.published,
            "organizer": self.organizer.username,
        }

class Ticket(Base):
    """tm.Store.Tickets"""

    __tablename__ = "tickets"
    __table_args__ = (CheckConstraint("price_paid >= 0"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    price_paid: Mapped[float]
    purchased_at: Mapped[datetime] = mapped_column(default=datetime.now)
    event: Mapped[Event] = relationship()
    owner: Mapped[User] = relationship()

    def transfer_ownership(self, new_owner: User) -> None: ...


class SessionToken(Base):
    """tm.Store.Session_Store"""

    __tablename__ = "session_tokens"

    # Only a hash of the token is stored, never the token itself.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime]
    user: Mapped[User] = relationship()