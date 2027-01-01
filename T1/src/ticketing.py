"""Event Ticket Booking System, starter skeleton.

Each class docstring starts with the tm identifier of the DFD element it represents.
Do not rename these classes or change their identifiers. You may add attributes, methods and new classes.
"""


from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, select, update, delete
from sqlalchemy.orm import Mapped, mapped_column, object_session, relationship

from database import Base
from security import hash_password, hash_token, new_token, verify_password

from werkzeug.exceptions import BadRequest, Conflict, NotFound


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
        now = datetime.now()
        db.execute(delete(SessionToken).where(SessionToken.expires_at <= now))  # purge
        db.add(SessionToken(token_hash=hash_token(token), user_id=self.id, role=self.role,
                            created_at=now, expires_at=now + timedelta(hours=2)))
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
    def browse_events(cls, db: Any, search_text: str = "") -> list[Event]:
        """tm.Flow.event_query
        tm.Flow.event_result

        Published events that have not happened yet, optionally filtered by text.
        """
        query = (select(Event)
                 .where(Event.published, Event.date > datetime.now())
                 .order_by(Event.date))
        wanted = search_text.casefold()
        return [e for e in db.scalars(query)
                if wanted in e.title.casefold() or wanted in e.description.casefold()]

    def purchase_ticket(self, event_id: int, promo_code: str | None = None) -> Ticket:
        """tm.Flow.purchase_query
        tm.Flow.ticket_record
        tm.Flow.purchase_data_result
        """
        event = self.db.get(Event, event_id)
        if event is None or not event.published:
            raise NotFound("Event not found")

        discount = 0
        if promo_code is not None:
            promo = self.db.scalar(select(PromoCode).where(
                PromoCode.event_id == event.id, PromoCode.code == promo_code))
            if promo is None:
                raise BadRequest("Unknown promo code")
            discount = promo.discount_percent

        # The price is worked out here, never taken from the request.
        price = Decimal(str(event.price)) * (100 - discount) / 100

        if not event.reserve_seat():
            raise Conflict("Event is sold out")
        ticket = Ticket(event=event, owner=self.user,
                        price_paid=float(price.quantize(Decimal("0.01"), ROUND_HALF_UP)))
        self.db.add(ticket)
        self.db.commit()  # seat and ticket are saved together, or not at all
        return ticket

    def list_tickets(self) -> list[Ticket]:
        """tm.Flow.ticket_query
        tm.Flow.ticket_result
        """
        query = select(Ticket).where(Ticket.owner_id == self.user.id).order_by(Ticket.id)
        return list(self.db.scalars(query))

    def view_ticket(self, ticket_id: int) -> Ticket:
        """tm.Flow.ticket_query
        tm.Flow.ticket_result
        """
        # Ownership is part of the query, so another user's ticket is never loaded.
        ticket = self.db.scalar(select(Ticket).where(
            Ticket.id == ticket_id, Ticket.owner_id == self.user.id))
        if ticket is None:
            raise NotFound("Ticket not found")
        return ticket

    def transfer_ticket(self, ticket_id: int, recipient_username_or_email: str) -> Ticket:
        """tm.Flow.ownership_query
        tm.Flow.recipient_query
        tm.Flow.ownership_result
        tm.Flow.recipient_result
        """
        ticket = self.view_ticket(ticket_id)  # 404 unless this user owns it

        value = recipient_username_or_email
        match = User.email == value.lower() if "@" in value else User.username == value
        recipient = self.db.scalar(select(User).where(match, User.role == "attendee"))
        if recipient is None or recipient.id == self.user.id:
            raise BadRequest("Recipient must be another registered attendee")

        ticket.transfer_ownership(recipient)
        return ticket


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

    def reserve_seat(self) -> bool:
        """tm.Flow.inventory_update

        Take one seat in a single statement, so two buyers cannot get the last one.
        """
        result = object_session(self).execute(
            update(Event)
            .where(Event.id == self.id, Event.published, Event.seats_left > 0)
            .values(seats_left=Event.seats_left - 1))
        return result.rowcount == 1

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


class PromoCode(Base):
    """tm.Store.Events"""

    __tablename__ = "promo_codes"
    __table_args__ = (
        UniqueConstraint("event_id", "code"),
        CheckConstraint("discount_percent BETWEEN 1 AND 100"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"))
    code: Mapped[str] = mapped_column(String(64))
    discount_percent: Mapped[int]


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

    def transfer_ownership(self, new_owner: User) -> None:
        """tm.Flow.ownership_update

        The change only happens if the owner is still who we think it is.
        """
        db = object_session(self)
        result = db.execute(
            update(Ticket)
            .where(Ticket.id == self.id, Ticket.owner_id == self.owner_id)
            .values(owner_id=new_owner.id)
            .execution_options(synchronize_session=False))
        if result.rowcount != 1:
            raise NotFound("Ticket not found")
        db.add(TransferRecord(ticket_id=self.id, from_user_id=self.owner_id,
                              to_user_id=new_owner.id))
        db.commit()  # new owner and history are saved together, or not at all
        db.refresh(self)
        self.owner = new_owner

    def to_dict(self) -> dict:
        """The ticket object described in API.md."""
        return {
            "id": self.id,
            "event_id": self.event_id,
            "owner": self.owner.username,
            "price_paid": self.price_paid,
            "purchased_at": self.purchased_at.isoformat(timespec="seconds"),
        }


class TransferRecord(Base):
    """tm.Store.Tickets

    Transfer history: who gave which ticket to whom, and when.
    """

    __tablename__ = "transfer_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    transferred_at: Mapped[datetime] = mapped_column(default=datetime.now)


class SessionToken(Base):
    """tm.Store.Session_Store"""

    __tablename__ = "session_tokens"

    # Only a hash of the token is stored, never the token itself.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    role: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    user: Mapped[User] = relationship()