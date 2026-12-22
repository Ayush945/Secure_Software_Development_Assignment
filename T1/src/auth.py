"""Bearer-token authentication, shared by every protected route."""
from datetime import datetime

from flask import request
from werkzeug.exceptions import Unauthorized

from security import hash_token
from ticketing import SessionToken


def current_session(db) -> SessionToken:
    """Return the session for the request's token, or stop with 401."""
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme != "Bearer" or not token:
        raise Unauthorized("Login required")
    session = db.get(SessionToken, hash_token(token))
    if session is None or session.expires_at <= datetime.now():
        raise Unauthorized("Login required")
    return session