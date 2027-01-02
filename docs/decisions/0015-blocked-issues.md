# 0015: Blocked issues wait, and a script starts them

Status: Accepted (2027-01-02)

## Context
Features build on each other. An agent that starts too early plans against code
that is about to change.

## Decision
- GitHub's "blocked by" link is the only record of what blocks what.
- `scripts/blocked.py` keeps a blocked issue from the agents, and starts it when
  its last blocker closes as completed. Draft is never started.
- It starts the agents with `workflow_dispatch`, which works with the workflow's
  own token, unlike a status change.

## Consequences
Release runs from two places, because closes made with the workflow's token
start no workflow. Those jobs need `actions: write`.
