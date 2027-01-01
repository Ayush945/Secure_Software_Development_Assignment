"""Event Ticket Booking System main entry point.

Every module of the application must be imported from this file, directly or through other modules.
The routes that should be implemented are described in API.md. 
"""

from __future__ import annotations

import os

from flask import Flask, jsonify, request, g
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException, NotFound, TooManyRequests, BadRequest

import ticketing
from audit import audit
from auth import current_session, optional_session, owned_event, require_role
from database import init_db
from schemas import CreateEventRequest, LoginRequest, PromoCodeRequest, PurchaseRequest, RegisterRequest, TransferRequest
from security import DUMMY_HASH, hash_password, verify_password
from throttle import RateLimiter


def create_app(database_url: str = "sqlite:///tickets.db") -> Flask:
    """Creates the Flask application, using the database at database_url.

    Open/Access the database using database_url, and not a hard-coded file 
    name written into the code.
    """
    app = Flask(__name__)
    app.config["DATABASE_URL"] = database_url
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # bigger request bodies get 413
    app.extensions["db"] = init_db(database_url)
    app.extensions["limiter"] = RateLimiter()
    register_error_handlers(app)
    register_security_headers(app)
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


def limit(app: Flask, action: str, who, attempts: int, seconds: int = 60) -> None:
    """Stop with 429 if this user or address is calling an action too often."""
    if not app.extensions["limiter"].allow((action, who), attempts, seconds):
        raise TooManyRequests("Too many requests, try again later")


def register_security_headers(app: Flask) -> None:
    @app.after_request
    def add_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"  # keeps tokens out of caches
        if request.is_secure:  # browsers only accept this over HTTPS
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def invalid_input(error: ValidationError):
        # Name the bad fields, but never echo back what was sent.
        fields = sorted({str(e["loc"][0]) for e in error.errors() if e["loc"]})
        return jsonify(error="Invalid input: " + (", ".join(fields) or "body")), 400

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        # 401, 404 and so on as JSON instead of Flask's HTML pages.
        if error.code in (401, 403, 404, 429):
            audit("refused", status=error.code, method=request.method, path=request.path)
        return jsonify(error=error.description), error.code

    @app.errorhandler(OverflowError)
    def number_too_large(error: OverflowError):
        return jsonify(error="Not found"), 404


def register_routes(app: Flask) -> None:
    @app.post("/register")
    def register():
        """tm.Process.Authentication
        tm.Flow.attendee_registration_request
        tm.Flow.attendee_registration_response
        """
        limit(app, "register", request.remote_addr, 60)
        data = RegisterRequest.model_validate(request.get_json(silent=True))
        with app.extensions["db"]() as db:
            try:
                attendee = ticketing.Attendee.register_account(
                    db, data.username, data.email, data.password)
            except IntegrityError:
                return jsonify(error="Username or email already registered"), 409
        audit("register", user=attendee.user.username)
        return jsonify(username=attendee.user.username, email=attendee.user.email), 201

    @app.post("/login")
    def login():
        """tm.Process.Authentication
        tm.Flow.attendee_login_request
        tm.Flow.organizer_login_request
        tm.Flow.credential_query
        tm.Flow.attendee_login_response
        tm.Flow.organizer_login_response
        tm.Flow.credential_result
        """
        data = LoginRequest.model_validate(request.get_json(silent=True))
        limiter = app.extensions["limiter"]
        user_and_address = (data.username, request.remote_addr)
        name_key = ("login-user", user_and_address)
        address_key = ("login-address", request.remote_addr)
        limit(app, "login-address", request.remote_addr, 30, 300)
        limit(app, "login-user", user_and_address, 5, 300)
        with app.extensions["db"]() as db:
            user = db.scalar(select(ticketing.User).where(
                ticketing.User.username == data.username))
            if user is None:
                verify_password(data.password, DUMMY_HASH)
            else:
                try:
                    token = user.authenticate(data.password)
                    limiter.reset(name_key)
                    limiter.release(address_key)  # only failures count
                    g.user_id = user.id
                    audit("login", user=user.username)
                    return jsonify(token=token), 200
                except ValueError:
                    pass
        audit("login_failed", user=data.username)
        return jsonify(error="Wrong username or password"), 401

    @app.post("/logout")
    def logout():
        """tm.Process.Authentication
        tm.Flow.attendee_logout_request
        tm.Flow.organizer_logout_request
        tm.Flow.attendee_logout_response
        tm.Flow.organizer_logout_response
        tm.Flow.logout_token_check
        tm.Flow.logout_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            limit(app, "logout", session.user_id, 30)
            audit("logout", user=session.user.username)
            session.user.log_out(session.token_hash)
        return "", 204

    @app.post("/events")
    def create_event():
        """tm.Process.Event_Management
        tm.Flow.create_event_request
        tm.Flow.event_token_check
        tm.Flow.event_data_write
        tm.Flow.create_event_response
        tm.Flow.event_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            require_role(session, "organizer")
            limit(app, "create-event", session.user_id, 30)
            data = CreateEventRequest.model_validate(request.get_json(silent=True))
            event = ticketing.Event(
                **data.model_dump(),
                seats_left=data.seating_capacity,
                published=False,
                organizer=session.user,
            )
            db.add(event)
            db.commit()
            audit("create_event", user=session.user.username, event=event.id)
            return jsonify(event.to_dict()), 201

    @app.post("/events/<int:event_id>/publish")
    def publish_event(event_id: int):
        """tm.Process.Event_Management
        tm.Flow.publish_event_request
        tm.Flow.event_token_check
        tm.Flow.event_query
        tm.Flow.event_data_write
        tm.Flow.publish_event_response
        tm.Flow.event_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            event = owned_event(db, event_id, session)
            limit(app, "publish", session.user_id, 30)
            event.published = True
            db.commit()
            audit("publish_event", user=session.user.username, event=event.id)
            return jsonify(event.to_dict()), 200

    @app.post("/events/<int:event_id>/promo-codes")
    def add_promo_code(event_id: int):
        """tm.Process.Event_Management
        tm.Flow.add_promo_code_request
        tm.Flow.event_token_check
        tm.Flow.event_query
        tm.Flow.event_data_write
        tm.Flow.add_promo_code_response
        tm.Flow.event_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            event = owned_event(db, event_id, session)
            limit(app, "promo", session.user_id, 30)
            data = PromoCodeRequest.model_validate(request.get_json(silent=True))
            db.add(ticketing.PromoCode(event_id=event.id, **data.model_dump()))
            try:
                db.commit()
            except IntegrityError:
                return jsonify(error="The event already has this code"), 409
            audit("add_promo_code", user=session.user.username, event=event.id)
        return jsonify(data.model_dump()), 201

    @app.get("/events")
    def list_events():
        """tm.Process.Event_Management
        tm.Flow.event_search_request
        tm.Flow.event_token_check
        tm.Flow.event_search_response
        tm.Flow.event_token_result
        """
        with app.extensions["db"]() as db:
            optional_session(db)
            limit(app, "search", request.remote_addr, 120)
            search = request.args.get("search", "")
            if len(search) > 100:
                raise BadRequest("Search text is too long")
            events = ticketing.Attendee.browse_events(db, search)
            return jsonify([e.to_dict() for e in events]), 200

    @app.get("/events/<int:event_id>")
    def get_event(event_id: int):
        """tm.Process.Event_Management
        tm.Flow.attendee_event_view_request
        tm.Flow.organizer_event_view_request
        tm.Flow.event_token_check
        tm.Flow.event_query
        tm.Flow.attendee_event_view_response
        tm.Flow.organizer_event_view_response
        tm.Flow.event_token_result
        """
        with app.extensions["db"]() as db:
            session = optional_session(db)
            limit(app, "view-event", request.remote_addr, 120)
            event = db.get(ticketing.Event, event_id)
            is_creator = (event is not None and session is not None
                          and event.organizer_id == session.user_id)
            if event is None or not (event.published or is_creator):
                raise NotFound("Event not found")
            return jsonify(event.to_dict()), 200

    @app.post("/events/<int:event_id>/purchase")
    def purchase_ticket(event_id: int):
        """tm.Process.Ticket_Purchase
        tm.Flow.purchase_request
        tm.Flow.purchase_token_check
        tm.Flow.purchase_response
        tm.Flow.purchase_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            require_role(session, "attendee")
            limit(app, "purchase", session.user_id, 30)
            # The body is optional, but if one is sent it must be valid.
            body = request.get_json(silent=True) if request.get_data() else {}
            data = PurchaseRequest.model_validate(body)
            attendee = ticketing.Attendee(session.user, db)
            ticket = attendee.purchase_ticket(event_id, data.promo_code)
            audit("purchase", user=session.user.username, ticket=ticket.id,
                  event=event_id, price_paid=ticket.price_paid)
            return jsonify(ticket.to_dict()), 201

    @app.get("/tickets")
    def list_tickets():
        """tm.Process.Ticket_Access
        tm.Flow.ticket_list_request
        tm.Flow.access_token_check
        tm.Flow.ticket_list_response
        tm.Flow.access_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            limit(app, "list-tickets", session.user_id, 120)
            tickets = ticketing.Attendee(session.user, db).list_tickets()
            return jsonify([t.to_dict() for t in tickets]), 200

    @app.get("/tickets/<int:ticket_id>")
    def get_ticket(ticket_id: int):
        """tm.Process.Ticket_Access
        tm.Flow.single_ticket_request
        tm.Flow.access_token_check
        tm.Flow.single_ticket_response
        tm.Flow.access_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            limit(app, "view-ticket", session.user_id, 60)
            ticket = ticketing.Attendee(session.user, db).view_ticket(ticket_id)
            return jsonify(ticket.to_dict()), 200

    @app.post("/tickets/<int:ticket_id>/transfer")
    def transfer_ticket(ticket_id: int):
        """tm.Process.Ticket_Transfer
        tm.Flow.transfer_request
        tm.Flow.transfer_token_check
        tm.Flow.transfer_response
        tm.Flow.transfer_token_result
        """
        with app.extensions["db"]() as db:
            session = current_session(db)
            limit(app, "transfer", session.user_id, 10)
            attendee = ticketing.Attendee(session.user, db)
            attendee.view_ticket(ticket_id)  # ownership is checked before the body
            data = TransferRequest.model_validate(request.get_json(silent=True))
            ticket = attendee.transfer_ticket(ticket_id, data.recipient)
            audit("transfer", user=session.user.username, ticket=ticket.id,
                  new_owner=ticket.owner.username)
            return jsonify(ticket.to_dict()), 200


if __name__ == "__main__":
    # HTTPS is used when both certificate files are given. Without them: HTTP, for local work only.
    cert, key = os.environ.get("TLS_CERT"), os.environ.get("TLS_KEY")
    create_app().run(ssl_context=(cert, key) if cert and key else None)