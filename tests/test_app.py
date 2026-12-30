from fastapi.testclient import TestClient

from app.main import app


def test_docs_page_is_served():
    response = TestClient(app).get("/docs")

    assert response.status_code == 200


def test_health_is_ok_when_database_is_readable(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200


def test_health_is_unavailable_when_database_is_unreadable(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "missing-dir" / "tasks.db"))

    response = TestClient(app).get("/health")

    assert response.status_code == 503


def test_health_is_unavailable_when_file_is_not_a_database(tmp_path, monkeypatch):
    database = tmp_path / "tasks.db"
    database.write_text("not a database" * 100)
    monkeypatch.setenv("TASKS_DB", str(database))

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_health_does_not_depend_on_the_tasks_table(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))

    # Without "with", the app does not start up, so the table is never created.
    response = TestClient(app).get("/health")

    assert response.status_code == 200


def test_each_request_is_logged(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))

    with caplog.at_level("INFO", logger="app.access"), TestClient(app) as client:
        client.get("/health")

    assert "GET /health 200" in caplog.text


def test_unhandled_errors_are_logged(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))

    def boom():
        raise RuntimeError("boom")

    monkeypatch.setattr("app.db.list_tasks", boom)

    with caplog.at_level("INFO", logger="app.access"):
        response = TestClient(app, raise_server_exceptions=False).get("/tasks")

    assert response.status_code == 500
    assert "GET /tasks" in caplog.text
    assert "RuntimeError: boom" in caplog.text
