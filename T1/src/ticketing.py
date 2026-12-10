"""Event Ticket Booking System, starter skeleton.

Each class docstring starts with the tm identifier of the DFD element it represents.
Do not rename these classes or change their identifiers. You may add attributes, methods and new classes.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any


class User:
    """tm.Store.Users"""

    username: str
    email: str
    password_hash: str
    role: str                   # "attendee" or "organizer"

    def authenticate(self, password: str) -> str: ...

    def log_out(self) -> None: ...


class Attendee:
    """tm.Actor.Attendee"""

    def __init__(self, user: User, db: Any) -> None:
        self.user = user
        self.db = db

    @classmethod
    def register_account(cls, db: Any, username: str, email: str, password: str) -> Attendee: ...

    @classmethod
    def browse_events(cls, db: Any, search_text: str = "") -> list[Event]: ...

    def purchase_ticket(self, event_id: int, promo_code: str | None = None) -> Ticket: ...

    def list_tickets(self) -> list[Ticket]: ...

    def view_ticket(self, ticket_id: int) -> Ticket: ...

    def transfer_ticket(self, ticket_id: int, recipient_username_or_email: str) -> Ticket: ...


class Event:
    """tm.Store.Events"""

    title: str
    description: str
    date: datetime
    location: str
    seating_capacity: int
    seats_left: int
    price: float
    published: bool
    organizer: User

    def reserve_seat(self) -> bool: ...


class Ticket:
    """tm.Store.Tickets"""

    event: Event
    owner: User
    price_paid: float
    purchased_at: datetime

    def transfer_ownership(self, new_owner: User) -> None: ...
