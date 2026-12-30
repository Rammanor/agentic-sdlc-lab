# Spec: Task tracker

Status: Approved (2026-12-29)

## Goal
A personal task tracker for one user: add, list, complete and delete tasks.

## Task
| Field | Rules |
|-------|-------|
| id | Integer, assigned by the app, never reused |
| title | Required, 1-200 characters after trimming spaces |
| description | Optional, at most 1000 characters after trimming spaces; null if missing or blank |
| completed | Boolean, false when created |
| created_at | UTC timestamp, assigned by the app |

## Requirements and acceptance criteria
| Action | Request | Success | Failure |
|--------|---------|---------|---------|
| Add | `POST /tasks` with `title` and optionally `description` | 201 and the new task | 422 if the title is missing, blank or over 200 characters, or the description is over 1000 characters; nothing is saved |
| List | `GET /tasks` | 200 and all tasks, oldest first; `[]` if none | |
| Complete | `POST /tasks/{id}/complete` | 200 and the task with `completed` true; repeating it gives the same result | 404 if no such task |
| Delete | `DELETE /tasks/{id}` | 204; the task no longer appears in the list | 404 if no such task |

Tasks are still there after the app restarts.

## Constraints
- Python 3.12, FastAPI, SQLite; tests with pytest, lint with ruff.
- Runs on the local machine only, so there is no login.

## Deployment
Added for stage 8 (approved 2026-12-29).

- The app runs in Docker on the user's machine and is reachable only from that
  machine, at `127.0.0.1:8000`, because it has no login.
- Tasks survive restarts and upgrades.
- It restarts automatically after a crash and when Docker starts.
- `GET /health` returns 200 when the app can read its database, otherwise 503.
- Logs show each request and any error.
- The running version can be identified, and the previous one restored.

## Out of scope
Multiple users, editing titles or descriptions, un-completing, due dates, priorities, tags,
search, filtering, remote access and cloud hosting.

## Confirmed decisions
1. The interface is an HTTP API only, used through FastAPI's `/docs` page. No custom web page or CLI.
2. The list shows completed tasks together with open ones.
3. Delete is permanent.
