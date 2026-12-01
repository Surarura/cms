import os
from collections.abc import Iterator
from pathlib import Path

from fastapi import Request
from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.orm import Session

PROJECT_DIR = Path(__file__).resolve().parent.parent


def create_sqlite_engine(path: Path) -> Engine:
    database_engine = create_engine(URL.create("sqlite", database=str(path.resolve())))

    @event.listens_for(database_engine, "connect")
    def configure_connection(connection, _connection_record):
        connection.execute("PRAGMA foreign_keys=ON").close()
        connection.create_function("casefold", 1, str.casefold, deterministic=True)

    return database_engine


database_path = Path(os.environ.get("CMS_DB_PATH", PROJECT_DIR / "catalog.sqlite3"))
engine = create_sqlite_engine(database_path)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.db_engine) as session:
        yield session
