# 0002: Use uv to manage dependencies

Status: Accepted (2026-12-29)

## Context
Local runs and CI need the same dependency versions.

## Decision
Use `uv` with `pyproject.toml` and a committed `uv.lock`.

## Alternatives
`pip` and `venv`: more manual steps to get reproducible versions.

## Consequences
Contributors and CI need `uv` installed.
