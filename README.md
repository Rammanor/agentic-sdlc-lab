# AI Lab

A place to learn AI features by building them. A small task tracker is the app
they are tried on, and every change goes through an agentic pipeline.

## Experiments

| Experiment | Status | Where |
|------------|--------|-------|
| Agentic SDLC: agents plan, code and review changes | Done | [Pipeline](docs/pipeline.md), [roadmap](docs/history/sdlc-roadmap.md) |
| Chat agent that manages tasks | Planned | |
| Evals for the agent | Planned | |
| MCP server for the task tracker | Later | |

## The app

A task tracker API: Python, FastAPI and SQLite. See the
[spec](docs/specs/task-tracker.md).

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync                             # install dependencies
uv run uvicorn app.main:app         # run, then open http://127.0.0.1:8000/docs
scripts/check.sh                    # lint, formatting, types and tests
```

## Docs

- [Pipeline](docs/pipeline.md): how an issue becomes a merged pull request.
- [Operations](docs/operations.md): release, deploy, roll back, error reporting.
- [Decisions](docs/decisions/): why things are the way they are.
