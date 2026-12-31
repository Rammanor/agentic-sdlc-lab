# AI Lab

Learning project: experiments with AI features, built through an agentic SDLC.
See README.md for the experiments and docs/pipeline.md for how changes land.
Explain the reason for each process step briefly as you go.

## Stack
Python 3.12, FastAPI, SQLite, pytest, ruff.

## Workflow
- Work from a spec in docs/specs/ or a GitHub issue. If neither exists, draft one first.
- Plan before editing; wait for approval of the plan. An unattended coding run
  follows the plan on its issue, which was either checked to touch no file in
  .github/CODEOWNERS or approved by the owner.
- Write a failing test before the implementation.
- One branch and one small PR per change. Never push to main or merge.
- Record significant design choices in docs/decisions/.
- Document every error response a route can return (`responses=` in the decorator).
