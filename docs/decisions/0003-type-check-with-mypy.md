# 0003: Type check with mypy

Status: Accepted (2026-12-29)

## Context
Tests only check the paths they run. Mismatched types elsewhere can go unnoticed.

## Decision
Run `mypy app tests` locally and in CI, with default settings.

## Alternatives
Pyright: also capable, but its Python package additionally needs Node.js.

## Consequences
Type errors fail CI. Default settings skip the bodies of unannotated functions.
