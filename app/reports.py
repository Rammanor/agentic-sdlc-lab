"""Report unexpected errors as GitHub issues, without any request data.

The repository is public, so an issue holds only what `_describe` puts in it.
"""

import hashlib
import json
import logging
import os
import traceback
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

# A child of app.access, so it logs through that logger's stdout handler.
log = logging.getLogger("app.access.reports")

APP_DIR = Path(__file__).parent
MARKER = "<!-- error-report:"
MAX_PER_HOUR = 5
RETRY_AFTER = timedelta(minutes=10)
TIMEOUT_SECONDS = 10
MAX_LOCATIONS = 20


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Fail on redirects, which would resend the token to another address."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _now() -> datetime:
    return datetime.now(UTC)


def _call(token: str, url: str, payload: dict[str, Any] | None = None) -> Any:
    """GET the URL, or POST the payload to it, and return the decoded JSON."""
    request = urllib.request.Request(
        url,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with _opener.open(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def _list_reports(token: str, url: str, **filters: str) -> list[dict[str, Any]]:
    """Return the matching issues that were filed by this module."""
    found: list[dict[str, Any]] = []
    page = 1
    while True:
        query = urlencode({**filters, "per_page": 100, "page": page})
        batch = _call(token, f"{url}?{query}")
        # The endpoint also returns pull requests, which may quote a report.
        found += [
            issue
            for issue in batch
            if "pull_request" not in issue and MARKER in (issue["body"] or "")
        ]
        if len(batch) < 100:
            return found
        page += 1


def _public_path(filename: str) -> str:
    """Shorten a path so that it does not reveal folders on this machine."""
    path = Path(filename)
    if path.is_relative_to(APP_DIR):
        return path.relative_to(APP_DIR.parent).as_posix()
    if "site-packages" in path.parts:
        return "/".join(path.parts[path.parts.index("site-packages") + 1 :])
    return path.name


def _describe(error: Exception, method: str, route: str | None) -> tuple[str, str, str]:
    """Return the marker, title and body. Never include the error's message."""
    kind = type(error).__qualname__
    if type(error).__module__ != "builtins":
        kind = f"{type(error).__module__}.{kind}"

    frames = list(traceback.extract_tb(error.__traceback__))
    # The first frame is the one that caught the error, so it says nothing.
    frames = frames[1:] or frames
    innermost = "unknown location"
    in_app: list[str] = []
    for frame in frames:
        innermost = f"{_public_path(frame.filename)}:{frame.lineno} in {frame.name}"
        if Path(frame.filename).is_relative_to(APP_DIR):
            in_app.append(innermost)
    location = in_app[-1] if in_app else innermost
    shown = in_app[-MAX_LOCATIONS:]
    if innermost not in shown:
        shown.append(innermost)

    digest = hashlib.sha256(f"{kind}|{location}".encode()).hexdigest()[:16]
    marker = f"{MARKER}{digest} -->"
    lines = [
        "The app hit an unexpected error. The full traceback is in its logs.",
        "",
        f"- Exception: `{kind}`",
        f"- Request: `{method} {route or 'unknown route'}`",
        f"- Version: `{os.environ.get('APP_VERSION', 'dev')}`",
        "",
        "Code locations, innermost last:",
        "",
        *[f"- `{place}`" for place in shown],
        "",
        marker,
    ]
    return marker, f"{kind} at {location}", "\n".join(lines)


class Reporter:
    def __init__(self) -> None:
        # One worker, so two reports never check for duplicates at the same time.
        self._worker = ThreadPoolExecutor(max_workers=1)
        self._attempts: dict[str, datetime] = {}
        self._created: list[datetime] = []
        self._stopped = False

    def report(self, error: Exception, method: str, route: str | None) -> None:
        """Queue a report and return at once. Never raises."""
        try:
            token = os.environ.get("ERROR_REPORT_TOKEN", "").strip()
            repo = os.environ.get("ERROR_REPORT_REPO", "").strip()
            if not token or not repo or self._stopped:
                return
            marker, title, body = _describe(error, method, route)
            # Skip repeats, so an error on every request does not flood GitHub.
            last = self._attempts.get(marker)
            if last is not None and _now() - last < RETRY_AFTER:
                return
            self._attempts[marker] = _now()
            self._worker.submit(self._send, token, repo, marker, title, body)
        # Deliberately broad: a failed report must not change the response.
        except Exception as problem:  # noqa: BLE001
            self._log_failure(problem)

    def wait(self) -> None:
        """Block until the reports queued so far are done. Used by the tests."""
        self._worker.submit(lambda: None).result()

    def _send(self, token: str, repo: str, marker: str, title: str, body: str) -> None:
        try:
            if self._stopped:
                return
            url = f"https://api.github.com/repos/{repo}/issues"
            open_reports = _list_reports(token, url, state="open")
            if any(marker in issue["body"] for issue in open_reports):
                return

            # Ask GitHub too, because a restart empties self._created.
            cutoff = _now() - timedelta(hours=1)
            since = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")
            recent = _list_reports(token, url, state="all", since=since)
            # "since" filters on the last update, so check the creation time.
            on_github = sum(
                datetime.fromisoformat(issue["created_at"]) > cutoff for issue in recent
            )
            self._created = [time for time in self._created if time > cutoff]
            if max(on_github, len(self._created)) >= MAX_PER_HOUR:
                log.warning("Error not reported: hourly limit reached")
                return

            # Counted before sending: a request that times out may have worked.
            self._created.append(_now())
            issue = _call(
                token,
                url,
                {"title": title, "body": body, "labels": ["bug"], "status": "Draft"},
            )
            # Without permission to set it, GitHub ignores the status and uses
            # Backlog, which starts an agent.
            if (issue.get("status") or {}).get("name") != "Draft":
                self._stopped = True
                log.error(
                    "Issue #%s was not created as Draft: reporting is off until restart",
                    issue["number"],
                )
        # Deliberately broad: nothing reads the result of the background thread.
        except Exception as problem:  # noqa: BLE001
            self._log_failure(problem)

    @staticmethod
    def _log_failure(problem: Exception) -> None:
        # Not the message: for a malformed header it contains the token.
        detail = type(problem).__name__
        if isinstance(problem, urllib.error.HTTPError):
            detail = f"HTTP {problem.code}"
        log.warning("Could not report an error to GitHub: %s", detail)


reporter = Reporter()
