#!/usr/bin/env bash
# All checks, shared by CI, the Claude Code Stop hook and people.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run ruff check
uv run ruff format --check
uv run mypy app tests
uv run pytest -q
