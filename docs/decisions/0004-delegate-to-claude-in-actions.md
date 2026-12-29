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

Update (2026-12-29): PRs that change code, tests, scripts or workflows are
also reviewed automatically, after one agent run had been observed. The review
only comments; it is not a required check.

## Alternatives
Review only on request (`@claude`): relies on remembering to ask.

## Consequences
`scripts/check.sh` runs code from the branch in a job that holds the token,
so only trigger the agent on content you have read.

## Update (2026-12-29): the agent opens pull requests
The agent now opens its own PR, and `gh pr merge` is blocked. Because a
command block is not a boundary, a second ruleset on `main` requires one
approval. Repository admins can bypass that ruleset when merging a PR, since
they cannot approve their own. The first ruleset (PR, passing check, resolved
threads) has no bypass.
