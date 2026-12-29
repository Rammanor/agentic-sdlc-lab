from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, StringConstraints

from app import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_table()
    yield


app = FastAPI(title="Task tracker", lifespan=lifespan)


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
