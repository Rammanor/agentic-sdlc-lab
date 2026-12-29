# 0009: Harden the public repository

Status: Accepted (2026-12-29)

## Context
The repository is public, and an agent with write access reads issue comments
and runs code.

## Decision
- Only collaborators can comment or open issues and PRs. This limit expires on
  2027-06-29 and must be renewed.
- Only admins can create, move or delete `v*` tags, which deployments build from.
- Actions are pinned to commits, and `conftest.py` is a protected file.
- External contributors' workflows need approval. Dependency alerts and private
  vulnerability reporting are on; the wiki is off.

## Consequences
Pinned actions do not update by themselves. Code in `app/` and `tests/` can
still merge unread (see 0008).
