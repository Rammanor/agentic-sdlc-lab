import sqlite3
from contextlib import closing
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
    assert task.keys() == {"id", "title", "description", "completed", "created_at"}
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


@pytest.mark.parametrize(
    "title",
    [
        "\u200b",  # zero-width space
        " \u200b \u200b ",  # mixed with spaces
        "\u200d\ufe0f",  # emoji joiner and variation selector, but no emoji
        "\u2060\ufeff\u00ad",  # word joiner, byte order mark, soft hyphen
        "\u202e",  # text direction override
        "\x00",  # control character
        "\u034f",  # combining grapheme joiner
        "\u115f\u1160\u3164\uffa0",  # Hangul fillers
        "\u17b4\u17b5",  # Khmer inherent vowels
        "\u180b\u180f",  # Mongolian variation selectors
        "\u2800",  # blank Braille pattern
        "\U000e0100",  # supplementary variation selector
    ],
)
def test_title_without_visible_characters_is_rejected_and_not_saved(client, title):
    response = client.post("/tasks", json={"title": title})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "title"]
    assert client.get("/tasks").json() == []


@pytest.mark.parametrize(
    "title",
    [
        "\U0001f468\u200d\U0001f469\u200d\U0001f467",  # family emoji with joiners
        "\u2764\ufe0f",  # red heart with a variation selector
        "\u200bBuy milk\u200b",
        "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",  # Persian, non-joiner
        ".",
        "\u0301",  # a lone accent is visible
        "\U0010fffd",  # private use
        "\U0001fae9",  # emoji newer than Python 3.12's Unicode data
    ],
)
def test_title_with_a_visible_character_is_kept_unchanged(client, title):
    response = client.post("/tasks", json={"title": title})

    assert response.status_code == 201
    assert response.json()["title"] == title
    assert client.get("/tasks").json()[0]["title"] == title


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


def test_complete_marks_the_task_completed(client):
    task = client.post("/tasks", json={"title": "Buy milk"}).json()

    response = client.post(f"/tasks/{task['id']}/complete")

    assert response.status_code == 200
    assert response.json() == {**task, "completed": True}
    assert client.get("/tasks").json() == [{**task, "completed": True}]


def test_completing_twice_gives_the_same_result(client):
    task = client.post("/tasks", json={"title": "Buy milk"}).json()

    first = client.post(f"/tasks/{task['id']}/complete")
    second = client.post(f"/tasks/{task['id']}/complete")

    assert second.status_code == 200
    assert second.json() == first.json()


@pytest.mark.parametrize("task_id", [999, 2**63, 10**19 - 1])
def test_completing_an_unknown_task_returns_404(client, task_id):
    response = client.post(f"/tasks/{task_id}/complete")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}


def test_completing_a_task_leaves_the_others_open(client):
    first = client.post("/tasks", json={"title": "First"}).json()
    second = client.post("/tasks", json={"title": "Second"}).json()

    client.post(f"/tasks/{first['id']}/complete")

    assert client.get("/tasks").json() == [{**first, "completed": True}, second]


def test_complete_documents_the_404_response(client):
    schema = client.get("/openapi.json").json()

    assert "404" in schema["paths"]["/tasks/{task_id}/complete"]["post"]["responses"]


def test_delete_removes_only_that_task(client):
    first = client.post("/tasks", json={"title": "First"}).json()
    second = client.post("/tasks", json={"title": "Second"}).json()

    response = client.delete(f"/tasks/{first['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/tasks").json() == [second]


@pytest.mark.parametrize("task_id", [999, 2**63, 10**19 - 1])
def test_deleting_an_unknown_task_returns_404(client, task_id):
    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}


def test_deleting_twice_returns_404(client):
    task = client.post("/tasks", json={"title": "Buy milk"}).json()
    client.delete(f"/tasks/{task['id']}")

    response = client.delete(f"/tasks/{task['id']}")

    assert response.status_code == 404


def test_deleted_ids_are_not_reused(client):
    task = client.post("/tasks", json={"title": "First"}).json()
    client.delete(f"/tasks/{task['id']}")

    new_task = client.post("/tasks", json={"title": "Second"}).json()

    assert new_task["id"] > task["id"]


def test_delete_documents_the_404_response(client):
    schema = client.get("/openapi.json").json()

    assert "404" in schema["paths"]["/tasks/{task_id}"]["delete"]["responses"]


BAD_IDS = [
    "0",
    "-1",
    str(-(2**63) - 1),
    "1_0",
    "1.0",
    "+1",
    "%201",
    "01",
    "-01",
    "-0",
    "1e0",
    "0x1",
    "１",
]


@pytest.mark.parametrize("task_id", BAD_IDS)
def test_completing_with_a_non_integer_id_returns_422(client, task_id):
    client.post("/tasks", json={"title": "Buy milk"})

    response = client.post(f"/tasks/{task_id}/complete")

    assert response.status_code == 422
    assert client.get("/tasks").json()[0]["completed"] is False


@pytest.mark.parametrize("task_id", BAD_IDS)
def test_deleting_with_a_non_integer_id_returns_422(client, task_id):
    client.post("/tasks", json={"title": "Buy milk"})

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 422
    assert len(client.get("/tasks").json()) == 1


@pytest.mark.parametrize("task_id", ["1" * 20, "1" * 5000, "-" + "1" * 5000])
def test_over_long_ids_return_422_not_500(client, task_id):
    # int() raises ValueError above 4300 digits, which would surface as a 500.
    assert client.post(f"/tasks/{task_id}/complete").status_code == 422
    assert client.delete(f"/tasks/{task_id}").status_code == 422


def test_ids_up_to_19_digits_still_return_404(client):
    assert client.post(f"/tasks/{'9' * 19}/complete").status_code == 404
    assert client.delete(f"/tasks/{'9' * 19}").status_code == 404


def test_plain_integer_ids_still_work(client):
    task = client.post("/tasks", json={"title": "Buy milk"}).json()

    assert client.post(f"/tasks/{task['id']}/complete").status_code == 200
    assert client.delete(f"/tasks/{task['id']}").status_code == 204


def test_routes_document_the_422_response(client):
    paths = client.get("/openapi.json").json()["paths"]

    assert "422" in paths["/tasks/{task_id}/complete"]["post"]["responses"]
    assert "422" in paths["/tasks/{task_id}"]["delete"]["responses"]


@pytest.mark.parametrize(("env", "version"), [("v1.2.3", "v1.2.3"), (None, "dev")])
def test_health_reports_the_running_version(client, monkeypatch, env, version):
    if env is None:
        monkeypatch.delenv("APP_VERSION", raising=False)
    else:
        monkeypatch.setenv("APP_VERSION", env)

    response = client.get("/health")

    assert response.json() == {"status": "ok", "version": version}


def test_description_is_saved_and_returned(client):
    body = {"title": "Buy milk", "description": "Two litres\nSemi-skimmed"}

    response = client.post("/tasks", json=body)

    assert response.status_code == 201
    task = response.json()
    assert task["description"] == "Two litres\nSemi-skimmed"
    assert client.get("/tasks").json() == [task]
    completed = client.post(f"/tasks/{task['id']}/complete").json()
    assert completed == {**task, "completed": True}


def test_description_is_trimmed(client):
    body = {"title": "Buy milk", "description": "  Two litres \n"}

    response = client.post("/tasks", json=body)

    assert response.json()["description"] == "Two litres"


@pytest.mark.parametrize(
    "extra", [{}, {"description": None}, {"description": ""}, {"description": " \n "}]
)
def test_missing_or_blank_description_is_null(client, extra):
    response = client.post("/tasks", json={"title": "Buy milk", **extra})

    assert response.status_code == 201
    assert response.json()["description"] is None


@pytest.mark.parametrize("description", ["a" * 1000, "  " + "a" * 1000 + "  "])
def test_description_length_limit_is_accepted(client, description):
    body = {"title": "Buy milk", "description": description}

    response = client.post("/tasks", json=body)

    assert response.status_code == 201
    assert response.json()["description"] == "a" * 1000


@pytest.mark.parametrize("description", ["a" * 1001, 123])
def test_invalid_description_is_rejected_and_not_saved(client, description):
    body = {"title": "Buy milk", "description": description}

    response = client.post("/tasks", json=body)

    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_add_documents_the_422_response(client):
    schema = client.get("/openapi.json").json()

    response = schema["paths"]["/tasks"]["post"]["responses"]["422"]
    assert response["description"] == "Invalid title or description"


def test_database_without_descriptions_is_upgraded(tmp_path):
    # The tasks table as it was created before descriptions were added.
    with closing(sqlite3.connect(tmp_path / "tasks.db")) as connection, connection:
        connection.execute(
            """
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO tasks (title, created_at) VALUES (?, ?)",
            ("Old", "2026-12-29T10:00:00+00:00"),
        )

    with TestClient(app) as client:
        old = client.get("/tasks").json()[0]
        new = client.post("/tasks", json={"title": "New", "description": "Text"}).json()

    assert old["title"] == "Old"
    assert old["description"] is None
    assert new["description"] == "Text"

    # Starting again must not try to add the column twice.
    with TestClient(app) as client:
        assert client.get("/tasks").json() == [old, new]
