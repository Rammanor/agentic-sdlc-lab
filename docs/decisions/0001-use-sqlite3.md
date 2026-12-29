# 0001: Use Python's built-in sqlite3

Status: Accepted (2026-12-29)

## Context
The task tracker stores one table for one local user.

## Decision
Use the standard library `sqlite3` module. All SQL lives in `app/db.py`;
routes and validation live in `app/main.py`. The database is `tasks.db`,
with an overridable path so each test gets an empty database. IDs use
`AUTOINCREMENT` so they are never reused.

## Alternatives
SQLAlchemy: more than one table needs.

## Consequences
No extra dependency. Schema changes have to be handled by hand.
