"""Event Ticket Booking System main entry point.

Every module of the application must be imported from this file, directly or through other modules.
The routes that should be implemented are described in API.md. 
"""


from __future__ import annotations

from flask import Flask, jsonify, request
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

import ticketing
from auth import current_session, require_role, owned_event
from database import init_db
from schemas import LoginRequest, RegisterRequest, CreateEventRequest
from security import DUMMY_HASH, hash_password, verify_password

def create_app(database_url: str = "sqlite:///tickets.db") -> Flask:
    """Creates the Flask application, using the database at database_url.

    Open/Access the database using database_url, and not a hard-coded file 
    name written into the code.
    """
    app = Flask(__name__)
    app.config["DATABASE_URL"] = database_url
    app.extensions["db"] = init_db(database_url)
    register_error_handlers(app)
    register_routes(app)
    return app


def create_organizer(app: Flask, username: str, email: str, password: str) -> None:
    """Creates an organizer account. Organizers should not be created through the API."""
    organizer = ticketing.User(
        username=username,
        email=email.lower(),
        password_hash=hash_password(password),
        role="organizer",
    )
    with app.extensions["db"]() as db:
        db.add(organizer)
        db.commit()


def not_implemented():
    return jsonify(error="Not implemented"), 501


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def invalid_input(error: ValidationError):
        # Name the bad fields, but never echo back what was sent.
        fields = sorted({str(e["loc"][0]) for e in error.errors() if e["loc"]})
        return jsonify(error="Invalid input: " + (", ".join(fields) or "body")), 400


    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        # 401, 404 and so on as JSON instead of Flask's HTML pages.
        return jsonify(error=error.description), error.code


def register_routes(app: Flask) -> None:
    @app.post("/register")
    def register():
        """tm.Process.Authentication
        tm.Flow.attendee_registration_request
        """
        data = RegisterRequest.model_validate(request.get_json(silent=True))
        with app.extensions["db"]() as db:
            try:
                attendee = ticketing.Attendee.register_account(
                    db, data.username, data.email, data.password)
            except IntegrityError:
                return jsonify(error="Username or email already registered"), 409
        return jsonify(username=attendee.user.username, email=attendee.user.email), 201

    @app.post("/login")
    def login():
        """tm.Process.Authentication
        tm.Flow.attendee_login_request
        tm.Flow.organizer_login_request
        tm.Flow.credential_query
        """
        data = LoginRequest.model_validate(request.get_json(silent=True))
        with app.extensions["db"]() as db:
            user = db.scalar(select(ticketing.User).where(
                ticketing.User.username == data.username))
            if user is None:
                verify_password(data.password, DUMMY_HASH)
            else:
                try:
                    return jsonify(token=user.authenticate(data.password)), 200
                except ValueError:
                    pass
        return jsonify(error="Wrong username or password"), 401

    @app.post("/logout")
    def logout():
        """tm.Process.Authentication
        tm.Flow.attendee_logout_request
        tm.Flow.organizer_logout_request
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            session.user.log_out(session.token_hash)
        return "", 204

    @app.post("/events")
    def create_event():
        """tm.Process.Event_Management
        tm.Flow.create_event_request
        tm.Flow.event_token_check
        tm.Flow.event_data_write
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            require_role(session, "organizer")
            data = CreateEventRequest.model_validate(request.get_json(silent=True))
            event = ticketing.Event(
                **data.model_dump(),
                seats_left=data.seating_capacity,
                published=False,
                organizer=session.user,
            )
            db.add(event)
            db.commit()
            return jsonify(event.to_dict()), 201
        

    @app.post("/events/<int:event_id>/publish")
    def publish_event(event_id: int):
        """tm.Process.Event_Management
        tm.Flow.publish_event_request
        tm.Flow.event_token_check
        tm.Flow.event_query
        tm.Flow.event_data_write
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            event = owned_event(db, event_id, session)
            event.published = True
            db.commit()
            return jsonify(event.to_dict()), 200

    @app.post("/events/<int:event_id>/promo-codes")
    def add_promo_code(event_id: int):
        return not_implemented()

    @app.get("/events")
    def list_events():
        return not_implemented()

    @app.get("/events/<int:event_id>")
    def get_event(event_id: int):
        return not_implemented()

    @app.post("/events/<int:event_id>/purchase")
    def purchase_ticket(event_id: int):
        return not_implemented()

    @app.get("/tickets")
    def list_tickets():
        return not_implemented()

    @app.get("/tickets/<int:ticket_id>")
    def get_ticket(ticket_id: int):
        return not_implemented()

    @app.post("/tickets/<int:ticket_id>/transfer")
    def transfer_ticket(ticket_id: int):
        return not_implemented()


if __name__ == "__main__":
    create_app().run()