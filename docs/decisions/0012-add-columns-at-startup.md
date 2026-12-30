# 0012: Add missing columns at startup

Status: Accepted (2026-12-30)

## Context
Issue #55 adds a description to tasks. Deployed databases already have a
`tasks` table, which `CREATE TABLE IF NOT EXISTS` leaves unchanged.

## Decision
`create_table` checks `PRAGMA table_info(tasks)` and runs
`ALTER TABLE ... ADD COLUMN` if the column is missing. New columns are nullable.

## Alternatives
A migration tool such as Alembic: too much for one table and one added column.
Recreating the table: risks losing tasks for no benefit.

## Consequences
Upgrading needs no manual step. Rolling back to the previous release still
works, because it ignores the extra nullable column. Renaming or removing a
column would need a different approach.
