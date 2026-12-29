# Agentic SDLC Lab

Learning project: the user is practising an agentic SDLC. See README.md for stages.
Explain the reason for each process step briefly as you go.

## Stack
Python 3.12, FastAPI, SQLite, pytest, ruff.

## Workflow
- Work from a spec in docs/specs/ or a GitHub issue. If neither exists, draft one first.
- Plan before editing; wait for approval of the plan. Exception: an unattended
  run started from Todo may continue if it touches no file in .github/CODEOWNERS.
- Write a failing test before the implementation.
- One branch and one small PR per change. Never push to main or merge.
- Record significant design choices in docs/decisions/.
- Document every error response a route can return (`responses=` in the decorator).
