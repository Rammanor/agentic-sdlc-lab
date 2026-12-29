# Agentic SDLC Lab

A practice project for learning a full agentic software development lifecycle.
The app (a small task tracker) is the vehicle; the process is the point.

## Roadmap

Each stage adds one capability. Finish its exit check before moving on.

| # | Stage | You learn | Exit check |
|---|-------|-----------|------------|
| 0 | Foundations | CLAUDE.md, permissions, GitHub setup | Repo on GitHub, `gh auth status` passes |
| 1 | Spec | Turning an idea into requirements with an agent | One approved spec in `docs/specs/` |
| 2 | Design and plan | Plan mode, decision records, issue breakdown | Issues with acceptance criteria |
| 3 | Build | Test-first implementation, branches, small PRs | First feature merged |
| 4 | Verify | CI in GitHub Actions, lint, types, tests | A failing check blocks a merge |
| 5 | Review | Agent code and security review, human approval | A real finding fixed before merge |
| 6 | Automate | Skills, hooks, subagents | A repeated step runs itself |
| 7 | Delegate | Agents triggered from issues and PRs | An issue becomes a reviewed PR |
| 8 | Release and operate | Deploy, logs, bug report to fix loop | A production bug fixed through the loop |

## Ground rules

- You approve specs, plans and merges; the agent does the drafting and building.
- Every change starts from a spec or an issue.
- When the agent gets something wrong twice, fix the instructions, not just the code.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync                             # install dependencies
uv run uvicorn app.main:app         # run, then open http://127.0.0.1:8000/docs
uv run pytest                       # tests
uv run ruff check                   # lint
uv run ruff format --check          # formatting
uv run mypy app tests               # types
```
