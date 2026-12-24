"""Bearer-token authentication, shared by every protected route."""

from datetime import datetime

from flask import request
from werkzeug.exceptions import Unauthorized, Forbidden, NotFound

from security import hash_token
from ticketing import SessionToken, Event


def current_session(db) -> SessionToken:
    """Return the session for the request's token, or stop with 401."""
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme != "Bearer" or not token:
        raise Unauthorized("Login required")
    session = db.get(SessionToken, hash_token(token))
    if session is None or session.expires_at <= datetime.now():
        raise Unauthorized("Login required")
    return session

def optional_session(db) -> SessionToken | None:
    """For public routes: None without a token, but 401 if the token sent is bad."""
    if "Authorization" not in request.headers:
        return None
    return current_session(db)



def require_role(session: SessionToken, role: str) -> None:
    """Stop with 403 unless the logged in user has this role."""
    if session.user.role != role:
        raise Forbidden("Not allowed")

def owned_event(db, event_id: int, session: SessionToken) -> Event:
    """Return the event only if the logged in organizer created it."""
    require_role(session, "organizer")
    event = db.get(Event, event_id)
    if event is None:
        raise NotFound("Event not found")
    if event.organizer_id != session.user_id:
        raise Forbidden("Not allowed")
    return event