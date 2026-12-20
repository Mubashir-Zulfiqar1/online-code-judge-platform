"""SQLAlchemy engine/session factory.

PostgreSQL (via psycopg) is the production database, selected by
DATABASE_URL. SQLite is used only when DATABASE_URL is unset, i.e.
local development and the test-suite (see app/config.py).
"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def make_engine(database_url: str):
    kwargs: dict = {"pool_pre_ping": True, "future": True}
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **kwargs)


def make_session_factory(database_url: str):
    engine = make_engine(database_url)
    return engine, sessionmaker(bind=engine, autoflush=False,
                                expire_on_commit=False, future=True)


def init_db(engine) -> None:
    from . import models  # noqa: F401  (register tables)
    Base.metadata.create_all(engine)
