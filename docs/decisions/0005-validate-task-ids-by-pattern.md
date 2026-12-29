# 0005: Validate task ids by pattern

Status: Accepted (2026-12-29)

## Context
Issue #18: `complete` and `delete` accepted ids such as `1.0` and `1_0`,
because pydantic's lenient `int` parsing coerces them.

## Decision
Take `task_id` as a `str` path parameter with the pattern
`^[1-9][0-9]{0,18}$`, then convert with `int()`. Ids are positive
whole numbers (they start at 1), so `0` and negatives are invalid. Invalid ids return
422 (FastAPI's default), documented in `responses=`. Leading zeros are
rejected. Ids longer than 19 digits are rejected too: without a cap, `int()`
raises `ValueError` above 4300 digits and the request would return a 500.
Valid but unknown positive integers (up to 19 digits, even beyond SQLite's
range) return 404. `0` and negatives return 422, not 404 (issue #24).

## Alternatives
`Annotated[int, Path(pattern=...)]`: pydantic can't apply a pattern to an
`int`. A `strict=True` int: rejects `1.0`, but path strings aren't typed, so
it would reject every id.

## Consequences
Handlers convert the id themselves. Reuse `TaskId` for any new id route.
