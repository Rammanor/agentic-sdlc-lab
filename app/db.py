import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open the database, commit on success and always close."""
    with closing(sqlite3.connect(os.environ.get("TASKS_DB", "tasks.db"))) as connection:
        connection.row_factory = sqlite3.Row
        with connection:
            yield connection


def create_table() -> None:
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                description TEXT
            )
            """
        )
        # Databases created before descriptions were added lack the column.
        columns = connection.execute("PRAGMA table_info(tasks)").fetchall()
        if "description" not in [column["name"] for column in columns]:
            connection.execute("ALTER TABLE tasks ADD COLUMN description TEXT")


def add_task(title: str, description: str | None) -> dict:
    with connect() as connection:
        row = connection.execute(
            "INSERT INTO tasks (title, description, created_at)"
            " VALUES (?, ?, ?) RETURNING *",
            (title, description, datetime.now(UTC).isoformat()),
        ).fetchone()
    return dict(row)


def list_tasks() -> list[dict]:
    with connect() as connection:
        rows = connection.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    return [dict(row) for row in rows]


def complete_task(task_id: int) -> dict | None:
    """Mark a task completed, or return None if there is no such task."""
    with connect() as connection:
        try:
            row = connection.execute(
                "UPDATE tasks SET completed = 1 WHERE id = ? RETURNING *",
                (task_id,),
            ).fetchone()
        except OverflowError:  # too large for SQLite, so no task has this id
            return None
    return dict(row) if row else None


def delete_task(task_id: int) -> bool:
    """Delete a task, returning False if there is no such task."""
    with connect() as connection:
        try:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        except OverflowError:  # too large for SQLite, so no task has this id
            return False
    return cursor.rowcount > 0


def check() -> bool:
    """Return True if the database can be opened and read."""
    try:
        with connect() as connection:
            connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except sqlite3.Error:
        return False
    return True
