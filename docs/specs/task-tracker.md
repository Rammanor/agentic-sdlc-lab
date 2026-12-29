# Spec: Task tracker

Status: Approved (2026-12-29)

## Goal
A personal task tracker for one user: add, list, complete and delete tasks.

## Task
| Field | Rules |
|-------|-------|
| id | Integer, assigned by the app, never reused |
| title | Required, 1-200 characters after trimming spaces |
| completed | Boolean, false when created |
| created_at | UTC timestamp, assigned by the app |

## Requirements and acceptance criteria
| Action | Request | Success | Failure |
|--------|---------|---------|---------|
| Add | `POST /tasks` with `title` | 201 and the new task | 422 if the title is missing, blank or over 200 characters; nothing is saved |
| List | `GET /tasks` | 200 and all tasks, oldest first; `[]` if none | |
| Complete | `POST /tasks/{id}/complete` | 200 and the task with `completed` true; repeating it gives the same result | 404 if no such task |
| Delete | `DELETE /tasks/{id}` | 204; the task no longer appears in the list | 404 if no such task |

Tasks are still there after the app restarts.

## Constraints
- Python 3.12, FastAPI, SQLite; tests with pytest, lint with ruff.
- Runs on the local machine only, so there is no login.

## Out of scope
Multiple users, editing titles, un-completing, due dates, priorities, tags,
search, filtering and deployment (stage 8 will revisit this).

## Confirmed decisions
1. The interface is an HTTP API only, used through FastAPI's `/docs` page. No custom web page or CLI.
2. The list shows completed tasks together with open ones.
3. Delete is permanent.
