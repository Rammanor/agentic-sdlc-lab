# 0006: Start the agent from the issue status

Status: Accepted (2026-12-29)

## Context
Moving an issue to Todo should start work without a comment.

## Decision
A separate workflow runs on `issues: status_changed`. It sets the status to
In progress as a fixed step, then the agent posts a plan and stops. Approval
goes through the existing `@claude` workflow. Each issue gets its own run;
different issues run in parallel. Issues labelled `manual` are skipped; an
explicit `@claude` mention still works on them.

## Alternatives
- Labels: an extra thing to manage beside the status.
- Letting the agent set the status: costs tokens and can be skipped.
- Adding the trigger to `claude.yml`: needs conditional steps and risks the
  working mention flow.

## Consequences
Issue statuses are a GitHub preview and may change. Setup steps are duplicated
between the two workflows. Assigning a Backlog issue moves it to Todo, which
also starts the agent.
