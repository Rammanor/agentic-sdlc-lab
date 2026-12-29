from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, StringConstraints

from app import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_table()
    yield


app = FastAPI(title="Task tracker", lifespan=lifespan)


# Pydantic's int parsing accepts "1_0", "1.0" and "+1", so take the id as a
# string, check its shape, and convert it afterwards. Only "0" or an optional
# minus sign followed by up to 19 digits without a leading zero is a valid id.
# The cap keeps int() under Python's 4300-digit string limit (else a 500).
TaskId = Annotated[str, Path(pattern=r"^(0|-?[1-9][0-9]{0,18})$")]

INVALID_ID: dict[int | str, dict[str, Any]] = {422: {"description": "Invalid task id"}}


class NewTask(BaseModel):
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]


class Task(BaseModel):
    id: int
    title: str
    completed: bool
    created_at: datetime


@app.post("/tasks", status_code=201)
def add_task(new_task: NewTask) -> Task:
    return Task.model_validate(db.add_task(new_task.title))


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
