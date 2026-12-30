# 0011: Models for review and mentions

Status: Accepted (2026-12-30)

## Context
No model was set, so a default could change without anyone deciding it.

## Decision
The review runs on Opus 5.6, being the last check before auto-merge. `@claude`
requests run on Sonnet 5.6. Both use medium effort and full model IDs.

## Consequences
Upgrading takes a pull request. Helper agents started by the review plugin may
choose their own models.
