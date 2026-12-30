# 0010: Separate planning and coding agents

Status: Accepted (2026-12-30). Replaces the single-run flow in 0006.

## Context
One unattended run both planned and implemented, with one model, and judged for
itself whether its plan touched a protected file.

## Decision
- Draft starts nothing. Backlog starts a planner that can only read and comment.
  Todo starts a coder that follows the plan.
- `scripts/plan_gate.py`, not an agent, compares the planned files with
  CODEOWNERS. Anything it cannot read counts as protected.
- Moving an issue to Todo by hand approves its plan.
- Both jobs are in one workflow, because a status change made with
  `GITHUB_TOKEN` starts no new run.
- The planner is Opus 5.6 and the coder Sonnet 5.6, both at medium effort. Full
  model IDs, so a new release changes nothing by itself.

## Consequences
The plan has to carry the design. The gate judges the plan, not the diff: the
branch rules still require the owner's approval if a protected file changes.
Upgrading a model takes a pull request.
