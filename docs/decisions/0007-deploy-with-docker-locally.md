# 0007: Deploy with Docker on the local machine

Status: Accepted (2026-12-29)

## Context
Stage 8 needs a running release with logs and upgrades. The app has one user
and no login.

## Decision
Run it with Docker Compose, published on `127.0.0.1` only, with the database
in a named volume. The user runs the deploy commands; the agent is not given
access to the Docker daemon.

## Alternatives
- A cloud host: would need a login first and may cost money.
- Adding the user to the `docker` group: gives root-level control to anything
  running as that user, including the agent.

## Consequences
The app is unavailable while WSL is shut down. The agent cannot inspect the
running app, so the user supplies logs when reporting a bug.
