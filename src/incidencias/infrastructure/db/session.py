"""Engine SQLite con WAL para concurrencia ligera en servidor pequeño."""
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from .models import Base


def crear_engine(db_path: Path | str, db_url: str | None = None):
    if db_url:
        url = db_url
    elif str(db_path) == ":memory:":
        url = "sqlite:///:memory:"
    else:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{db_path}"

    if "sqlite" in url:
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _pragmas(dbapi_conn, _):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA busy_timeout=5000")
            cur.close()
    else:
        engine = create_engine(url)

    Base.metadata.create_all(engine)
    return engine


def crear_session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)
