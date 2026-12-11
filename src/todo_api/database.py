"""SQLite database setup and connection management."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


SCHEMA = """
CREATE TABLE IF NOT EXISTS todos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_todos_completed ON todos (completed);
"""


@contextmanager
def connect(database_path: str) -> Iterator[sqlite3.Connection]:
    """Open and close a SQLite connection for one operation."""
    connection = sqlite3.connect(database_path)
    try:
        connection.row_factory = sqlite3.Row
        connection.create_function("casefold", 1, str.casefold, deterministic=True)
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: str) -> None:
    """Create the todo table and its filtering index if needed."""
    with connect(database_path) as connection:
        connection.executescript(SCHEMA)
