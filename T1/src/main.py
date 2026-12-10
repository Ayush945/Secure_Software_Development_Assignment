"""Event Ticket Booking System main entry point.

Every module of the application must be imported from this file, directly or through other modules.
The routes that should be implemented are described in API.md. 
"""
from __future__ import annotations

from flask import Flask, jsonify

import ticketing


def create_app(database_url: str = "sqlite:///tickets.db") -> Flask:
    """Creates the Flask application, using the database at database_url.

    Open/Access the database using database_url, and not a hard-coded file 
    name written into the code.
    """
    app = Flask(__name__)
    app.config["DATABASE_URL"] = database_url
    register_routes(app)
    return app


def create_organizer(app: Flask, username: str, email: str, password: str) -> None:
    """Creates an organizer account. Organizers should not be created through the API."""
    raise NotImplementedError


def not_implemented():
    return jsonify(error="Not implemented"), 501


def register_routes(app: Flask) -> None:
    @app.post("/register")
    def register():
        return not_implemented()

    @app.post("/login")
    def login():
        return not_implemented()

    @app.post("/logout")
    def logout():
        return not_implemented()

    @app.post("/events")
    def create_event():
        return not_implemented()

    @app.post("/events/<int:event_id>/publish")
    def publish_event(event_id: int):
        return not_implemented()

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
