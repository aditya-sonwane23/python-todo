"""Todo persistence operations."""

import sqlite3
from datetime import datetime, timezone
from typing import Any

from todo_api.database import connect
from todo_api.models import TodoResponse


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_todo(row: sqlite3.Row) -> TodoResponse:
    return TodoResponse(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        completed=bool(row["completed"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class TodoRepository:
    """Read and write todos in a SQLite database."""

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path

    def create(self, title: str, description: str, completed: bool) -> TodoResponse:
        now = _utc_now()
        with connect(self.database_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO todos (title, description, completed, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (title, description, int(completed), now, now),
            )
            row = connection.execute(
                "SELECT * FROM todos WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        if row is None:
            raise RuntimeError("Inserted todo could not be retrieved")
        return _to_todo(row)

    def list(
        self, completed: bool | None, limit: int, offset: int, q: str | None = None
    ) -> list[TodoResponse]:
        query = "SELECT * FROM todos"
        parameters: list[Any] = []
        conditions: list[str] = []
        search_term = q.strip().casefold() if q is not None else ""
        if completed is not None:
            conditions.append("completed = ?")
            parameters.append(int(completed))
        if search_term:
            conditions.append(
                "(instr(casefold(title), ?) > 0 "
                "OR instr(casefold(description), ?) > 0)"
            )
            parameters.extend((search_term, search_term))
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY id LIMIT ? OFFSET ?"
        parameters.extend((limit, offset))
        with connect(self.database_path) as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [_to_todo(row) for row in rows]

    def get(self, todo_id: int) -> TodoResponse | None:
        with connect(self.database_path) as connection:
            row = connection.execute(
                "SELECT * FROM todos WHERE id = ?", (todo_id,)
            ).fetchone()
        return _to_todo(row) if row is not None else None

    def update(self, todo_id: int, changes: dict[str, Any]) -> TodoResponse | None:
        if not changes:
            return self.get(todo_id)

        updated_at = _utc_now()
        assignments = [f"{field} = ?" for field in changes]
        assignments.append("updated_at = ?")
        parameters = [
            int(value) if field == "completed" else value
            for field, value in changes.items()
        ]
        parameters.extend((updated_at, todo_id))
        with connect(self.database_path) as connection:
            cursor = connection.execute(
                f"UPDATE todos SET {', '.join(assignments)} WHERE id = ?",
                parameters,
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                "SELECT * FROM todos WHERE id = ?", (todo_id,)
            ).fetchone()
        if row is None:
            return None
        return _to_todo(row)

    def delete(self, todo_id: int) -> bool:
        with connect(self.database_path) as connection:
            cursor = connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        return cursor.rowcount > 0
