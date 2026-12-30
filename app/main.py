import logging
import os
import sys
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Path, Request, Response
from pydantic import BaseModel, StringConstraints

from app import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_table()
    yield


app = FastAPI(title="Task tracker", lifespan=lifespan)

# Log to stdout so `docker compose logs` shows requests and errors.
access_log = logging.getLogger("app.access")
if not access_log.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    access_log.addHandler(_handler)
    access_log.setLevel(logging.INFO)


@app.middleware("http")
async def log_requests(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    try:
        response = await call_next(request)
    except Exception:
        access_log.exception("%s %s 500", request.method, request.url.path)
        raise
    access_log.info("%s %s %d", request.method, request.url.path, response.status_code)
    return response


# Pydantic's int parsing accepts "1_0", "1.0" and "+1", so take the id as a
# string, check its shape, and convert it afterwards. Ids are positive whole
# numbers: 1 to 19 digits without a leading zero, so 0 and negatives are invalid.
# The cap keeps int() under Python's 4300-digit string limit (else a 500).
TaskId = Annotated[str, Path(pattern=r"^[1-9][0-9]{0,18}$")]

INVALID_ID: dict[int | str, dict[str, Any]] = {422: {"description": "Invalid task id"}}


class NewTask(BaseModel):
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    description: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None
    ) = None


class Task(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool
    created_at: datetime


@app.post(
    "/tasks",
    status_code=201,
    responses={422: {"description": "Invalid title or description"}},
)
def add_task(new_task: NewTask) -> Task:
    # A blank description is stored as NULL, the same as a missing one.
    row = db.add_task(new_task.title, new_task.description or None)
    return Task.model_validate(row)


@app.get("/tasks")
def list_tasks() -> list[Task]:
    return [Task.model_validate(row) for row in db.list_tasks()]


@app.post(
    "/tasks/{task_id}/complete",
    responses={404: {"description": "Task not found"}, **INVALID_ID},
)
def complete_task(task_id: TaskId) -> Task:
    row = db.complete_task(int(task_id))
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return Task.model_validate(row)


@app.delete(
    "/tasks/{task_id}",
    status_code=204,
    responses={404: {"description": "Task not found"}, **INVALID_ID},
)
def delete_task(task_id: TaskId) -> None:
    if not db.delete_task(int(task_id)):
        raise HTTPException(status_code=404, detail="Task not found")


@app.get(
    "/health",
    responses={503: {"description": "The database cannot be read"}},
)
def health() -> dict[str, str]:
    if not db.check():
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")}
