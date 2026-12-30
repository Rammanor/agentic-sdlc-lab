"""Error reports, sent to a fake GitHub held in memory."""

import io
import json
import logging
import re
import sys
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from email.message import Message
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app import reports
from app.main import app

ROOT = Path(__file__).parent.parent
ISSUES_URL = "https://api.github.com/repos/owner/repo/issues"


class FakeGitHub:
    def __init__(self):
        self.now = datetime(2026, 12, 30, 12, tzinfo=UTC)
        self.requests = []
        self.issues = []
        self.status = "Draft"
        self.failure = None
        self.gate = None
        self.reporter = None

    def open(self, request, timeout):
        self.requests.append(request)
        if self.gate is not None:
            self.gate.wait(timeout=5)
        if self.failure is not None:
            raise self.failure
        if request.get_method() == "POST":
            issue = self.add(**json.loads(request.data))
            issue["status"] = {"name": self.status}
            return io.BytesIO(json.dumps(issue).encode())
        query = parse_qs(urlsplit(request.full_url).query)
        state = query["state"][0]
        page, size = int(query["page"][0]), int(query["per_page"][0])
        found = [i for i in self.issues if state in ("all", i["state"])]
        return io.BytesIO(json.dumps(found[(page - 1) * size : page * size]).encode())

    def add(self, **fields):
        issue = {
            "number": len(self.issues) + 1,
            "state": "open",
            "body": None,
            "created_at": self.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            **fields,
        }
        self.issues.append(issue)
        return issue

    def posts(self):
        return [r for r in self.requests if r.get_method() == "POST"]

    def payloads(self):
        return [json.loads(r.data) for r in self.posts()]

    def restart(self, monkeypatch):
        self.reporter = reports.Reporter()
        monkeypatch.setattr("app.main.reporter", self.reporter)


@pytest.fixture
def github(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.db"))
    monkeypatch.setenv("APP_VERSION", "v1.2.3")
    monkeypatch.setenv("ERROR_REPORT_TOKEN", "secret-token")
    monkeypatch.setenv("ERROR_REPORT_REPO", "owner/repo")
    fake = FakeGitHub()
    monkeypatch.setattr("app.reports._opener.open", fake.open)
    monkeypatch.setattr("app.reports._now", lambda: fake.now)
    fake.restart(monkeypatch)
    return fake


def break_db(monkeypatch, function, error):
    def boom(*args):
        raise error

    monkeypatch.setattr(f"app.db.{function}", boom)


def request(github, method="GET", url="/tasks", **kwargs):
    client = TestClient(app, raise_server_exceptions=False)
    response = client.request(method, url, **kwargs)
    github.reporter.wait()
    return response


def report_new_error(github, name):
    """Report an error of a type of its own, so it is distinct from the others."""
    kind = type(name, (Exception,), {})
    try:
        raise kind
    except kind as error:
        github.reporter.report(error, "GET", "/tasks")
    github.reporter.wait()


def test_an_error_files_a_draft_bug(github, monkeypatch):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))

    response = request(github)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    [post] = github.posts()
    assert post.full_url == ISSUES_URL
    [payload] = github.payloads()
    assert set(payload) == {"title", "body", "labels", "status"}
    assert payload["labels"] == ["bug"]
    assert payload["status"] == "Draft"
    assert "`RuntimeError`" in payload["body"]
    assert "`GET /tasks`" in payload["body"]
    assert "`v1.2.3`" in payload["body"]
    assert re.search(r"app/main\.py:\d+ in list_tasks", payload["body"])


def test_a_report_holds_no_request_data(github, monkeypatch):
    break_db(monkeypatch, "complete_task", RuntimeError("PRIVATE-message"))

    response = request(
        github,
        "POST",
        "/tasks/424242/complete?q=PRIVATE-query",
        headers={"X-Private": "PRIVATE-header"},
        json={"secret": "PRIVATE-body"},
    )

    assert response.status_code == 500
    [post] = github.posts()
    payload = post.data.decode()
    assert "/tasks/{task_id}/complete" in payload
    for secret in ["PRIVATE", "424242", "secret-token", str(ROOT)]:
        assert secret not in payload


@pytest.mark.parametrize(
    ("method", "url", "status"),
    [
        ("POST", "/tasks", 422),
        ("POST", "/tasks/999/complete", 404),
        ("GET", "/nothing-here", 404),
        ("PUT", "/tasks", 405),
    ],
)
def test_client_errors_are_not_reported(github, method, url, status):
    with TestClient(app) as client:
        response = client.request(method, url, json={})
    github.reporter.wait()

    assert response.status_code == status
    assert github.requests == []


def test_unavailable_health_is_not_reported(github, tmp_path, monkeypatch):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "missing-dir" / "tasks.db"))

    response = request(github, url="/health")

    assert response.status_code == 503
    assert github.requests == []


@pytest.mark.parametrize("name", ["ERROR_REPORT_TOKEN", "ERROR_REPORT_REPO"])
@pytest.mark.parametrize("value", [None, "", " "])
def test_reporting_is_off_without_both_settings(github, monkeypatch, name, value):
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))

    response = request(github)

    assert response.status_code == 500
    assert github.requests == []


def test_a_repeat_soon_after_does_not_contact_github(github, monkeypatch):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    request(github)
    sent = len(github.requests)
    github.now += timedelta(minutes=9)

    request(github)

    assert len(github.requests) == sent


@pytest.mark.parametrize("others", [0, 100])
def test_an_open_report_is_not_filed_again_after_a_restart(github, monkeypatch, others):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    for number in range(others):
        github.add(body=None if number % 2 else "Something else")
    request(github)
    github.restart(monkeypatch)

    request(github)

    assert len(github.posts()) == 1


def test_an_error_is_filed_again_after_its_issue_is_closed(github, monkeypatch):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    request(github)
    github.issues[0]["state"] = "closed"
    github.now += timedelta(minutes=11)

    request(github)

    assert len(github.posts()) == 2


def test_a_pull_request_does_not_count_as_the_report(github, monkeypatch):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    request(github)
    github.issues[0]["pull_request"] = {}
    github.restart(monkeypatch)

    request(github)

    assert len(github.posts()) == 2


def test_type_and_location_tell_errors_apart(github, monkeypatch):
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    request(github)
    break_db(monkeypatch, "list_tasks", ValueError("boom"))
    request(github)
    break_db(monkeypatch, "delete_task", RuntimeError("boom"))
    request(github, "DELETE", "/tasks/1")

    assert len(github.posts()) == 3


@pytest.mark.parametrize("restart", [False, True])
def test_at_most_five_new_issues_an_hour(github, monkeypatch, caplog, restart):
    for number in range(5):
        report_new_error(github, f"Error{number}")
    if restart:
        github.restart(monkeypatch)

    report_new_error(github, "Sixth")

    assert len(github.posts()) == 5
    assert "hourly limit reached" in caplog.text

    github.now += timedelta(hours=1, seconds=1)
    report_new_error(github, "Sixth")

    assert len(github.posts()) == 6


@pytest.mark.parametrize(
    ("failure", "logged"),
    [
        (
            urllib.error.HTTPError(ISSUES_URL, 401, "secret-token", Message(), None),
            "HTTP 401",
        ),
        (TimeoutError("secret-token"), "TimeoutError"),
        (ValueError("Invalid header value b'Bearer secret-token'"), "ValueError"),
    ],
)
def test_a_failure_to_report_is_only_logged(
    github, monkeypatch, caplog, failure, logged
):
    github.failure = failure
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))

    with caplog.at_level(logging.INFO, logger="app.access"):
        response = request(github)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert f"Could not report an error to GitHub: {logged}" in caplog.text
    assert "RuntimeError: boom" in caplog.text
    assert "secret-token" not in caplog.text


def test_the_response_does_not_wait_for_github(github, monkeypatch):
    github.gate = threading.Event()
    break_db(monkeypatch, "list_tasks", RuntimeError("boom"))
    client = TestClient(app, raise_server_exceptions=False)

    try:
        response = client.get("/tasks")

        assert response.status_code == 500
        assert github.posts() == []
    finally:
        github.gate.set()
    github.reporter.wait()
    assert len(github.posts()) == 1


def test_reporting_stops_if_an_issue_is_not_a_draft(github, caplog):
    github.status = "Backlog"
    report_new_error(github, "First")
    sent = len(github.requests)

    report_new_error(github, "Second")

    assert len(github.requests) == sent
    assert "was not created as Draft" in caplog.text


def test_an_unmatched_route_is_named_unknown(github):
    github.reporter.report(RuntimeError(), "GET", None)
    github.reporter.wait()

    [payload] = github.payloads()
    assert "`GET unknown route`" in payload["body"]


def test_redirects_are_not_followed():
    handler = reports._NoRedirect()
    original = urllib.request.Request(ISSUES_URL)

    assert (
        handler.redirect_request(
            original, None, 301, "Moved", {}, "https://example.com"
        )
        is None
    )


@pytest.mark.parametrize(
    ("filename", "public"),
    [
        (str(ROOT / "app" / "main.py"), "app/main.py"),
        ("/venv/lib/python3.12/site-packages/starlette/a.py", "starlette/a.py"),
        ("/home/someone/elsewhere/script.py", "script.py"),
    ],
)
def test_paths_do_not_reveal_folders(filename, public):
    assert reports._public_path(filename) == public


def test_a_very_deep_traceback_is_shortened(github):
    outside: dict = {}
    exec(compile("def fail():\n    raise RuntimeError", "/x/lib.py", "exec"), outside)  # noqa: S102
    inside: dict = {"fail": outside["fail"]}
    source = "def dive(n):\n    return dive(n - 1) if n else fail()"
    exec(compile(source, str(ROOT / "app" / "deep.py"), "exec"), inside)  # noqa: S102
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(3000)
    try:
        inside["dive"](1100)
    except RuntimeError as error:
        github.reporter.report(error, "GET", "/tasks")
    finally:
        sys.setrecursionlimit(limit)
    github.reporter.wait()

    [payload] = github.payloads()
    locations = [n for n in payload["body"].splitlines() if re.match(r"- `\S+:\d", n)]
    assert len(locations) == 21
    assert locations[-1] == "- `lib.py:2 in fail`"
