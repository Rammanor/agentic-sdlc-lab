from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def test_add_returns_the_new_task(client):
    response = client.post("/tasks", json={"title": "Buy milk"})

    assert response.status_code == 201
    task = response.json()
    assert task.keys() == {"id", "title", "completed", "created_at"}
    assert isinstance(task["id"], int)
    assert task["title"] == "Buy milk"
    assert task["completed"] is False
    assert datetime.fromisoformat(task["created_at"]).utcoffset() == timedelta(0)


def test_title_is_trimmed(client):
    response = client.post("/tasks", json={"title": "  Buy milk \n"})

    assert response.json()["title"] == "Buy milk"


@pytest.mark.parametrize("title", ["a", "a" * 200, "  " + "a" * 200 + "  "])
def test_title_length_limits_are_accepted(client, title):
    response = client.post("/tasks", json={"title": title})

    assert response.status_code == 201


@pytest.mark.parametrize(
    "body", [{}, {"title": ""}, {"title": "   "}, {"title": "a" * 201}]
)
def test_invalid_title_is_rejected_and_not_saved(client, body):
    response = client.post("/tasks", json=body)

    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_list_is_empty_without_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_all_tasks_oldest_first(client):
    first = client.post("/tasks", json={"title": "First"}).json()
    second = client.post("/tasks", json={"title": "Second"}).json()

    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == [first, second]


def test_tasks_survive_a_restart():
    with TestClient(app) as client:
        task = client.post("/tasks", json={"title": "Buy milk"}).json()

    with TestClient(app) as client:
        assert client.get("/tasks").json() == [task]
