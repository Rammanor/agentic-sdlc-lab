# 0004: Delegate issues to Claude in GitHub Actions

Status: Accepted (2026-12-29)

## Context
Stage 7: an agent should turn an issue into a PR without a local session.
The repository is public.

## Decision
Run `anthropics/claude-code-action` when `@claude` is mentioned, using a
subscription token stored as a repository secret. Keep the action's default
that only users with write access can trigger it. Allow `scripts/check.sh`,
with at most 30 turns and 15 minutes per run. A human reviews and merges.

## Alternatives
Automatic review of every PR: left out for now, to judge one agent's
behavior and cost first.

## Consequences
`scripts/check.sh` runs code from the branch in a job that holds the token,
so only trigger the agent on content you have read.
