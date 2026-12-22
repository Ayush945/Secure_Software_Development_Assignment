"""Database setup: the base class for all tables and the connection code."""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    """Every table class inherits from this."""


def init_db(database_url: str) -> sessionmaker:
    """Connect to database_url, create missing tables, return a session factory."""
    engine = create_engine(database_url)

    if engine.dialect.name == "sqlite":
        # SQLite ignores foreign keys unless this is switched on per connection.
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)