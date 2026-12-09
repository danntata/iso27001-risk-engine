"""Engine/session factory. Defaults to a local SQLite file; any SQLAlchemy URL
(e.g. postgresql+psycopg://...) can be supplied via RISK_ENGINE_DB_URL."""
from __future__ import annotations

import os

from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from risk_engine.annex_a import ANNEX_A
from risk_engine.models import Base, Control

DEFAULT_URL = "sqlite:///risk_engine.db"


def make_engine(url: str | None = None) -> Engine:
    """Create an engine; enables SQLite foreign-key enforcement."""
    url = url or os.environ.get("RISK_ENGINE_DB_URL", DEFAULT_URL)
    engine = create_engine(url)
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):  # pragma: no cover - trivial
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return engine


def init_db(engine: Engine) -> sessionmaker[Session]:
    """Create tables, load the 93 Annex A controls once, return a session factory."""
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as s:
        existing = set(s.scalars(select(Control.id)))
        s.add_all(
            Control(id=c.id, title=c.title, theme=c.theme, effect=c.effect)
            for c in ANNEX_A
            if c.id not in existing
        )
        s.commit()
    return factory
