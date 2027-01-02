"""Run scripts/blocked.py with a fake gh."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "blocked.py"

# Answers `gh api PATH` from a fixture and records every other command.
FAKE_GH = f"""#!{sys.executable}
import json, os, sys
args = sys.argv[1:]
if args[0] == "api":
    print(json.dumps(json.loads(os.environ["API"])[args[1]]))
else:
    with open(os.environ["CALLS"], "a") as calls:
        calls.write(json.dumps(args) + "\\n")
"""

PREFIX = "repos/owner/repo/issues"


def issue(number, state="open", reason=None, status=2, category="backlog", labels=()):
    return {
        "number": number,
        "state": state,
        "state_reason": reason,
        "status": {"id": status, "category": category},
        "labels": [{"name": name} for name in labels],
        "repository_url": "https://api.github.com/repos/owner/repo",
    }


TODO = {"status": 3, "category": "planned"}
DRAFT = {"status": 9, "category": "backlog"}


@pytest.fixture
def run(tmp_path):
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    calls = tmp_path / "calls"

    def run(command, number, api):
        env = os.environ | {
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "GITHUB_REPOSITORY": "owner/repo",
            "API": json.dumps(api),
            "CALLS": str(calls),
        }
        result = subprocess.run(
            [sys.executable, str(SCRIPT), command, str(number)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        made = calls.read_text().splitlines() if calls.exists() else []
        return result.stdout.strip(), [json.loads(line) for line in made]

    return run


def gate_api(subject, *blockers):
    return {
        f"{PREFIX}/5": subject,
        f"{PREFIX}/5/dependencies/blocked_by?per_page=100": list(blockers),
    }


@pytest.mark.parametrize(
    ("subject", "action"),
    [
        (issue(5), "plan"),
        (issue(5, **TODO), "code"),
        (issue(5, **DRAFT), "none"),
        (issue(5, state="closed"), "none"),
        (issue(5, labels=["Manual"]), "none"),
    ],
)
def test_gate_follows_the_status(run, subject, action):
    assert run("gate", 5, gate_api(subject)) == (action, [])


def test_gate_ignores_completed_blockers(run):
    done = issue(4, state="closed", reason="completed")

    assert run("gate", 5, gate_api(issue(5), done))[0] == "plan"


@pytest.mark.parametrize(
    "blocker", [issue(4), issue(4, state="closed", reason="not_planned")]
)
def test_gate_holds_a_blocked_issue_and_says_why(run, blocker):
    action, calls = run("gate", 5, gate_api(issue(5), blocker))

    assert action == "none"
    assert calls[0][:3] == ["issue", "comment", "5"]
    assert "#4" in calls[0][-1]


def release_api(blocked, reason="completed", blockers=()):
    closed = issue(4, state="closed", reason=reason)
    return {
        f"{PREFIX}/4": closed,
        f"{PREFIX}/4/dependencies/blocking?per_page=100": [blocked],
        f"{PREFIX}/5": blocked,
        f"{PREFIX}/5/dependencies/blocked_by?per_page=100": [closed, *blockers],
    }


START = ["workflow", "run", "claude-agents.yml", "--repo", "owner/repo"]


@pytest.mark.parametrize("blocked", [issue(5), issue(5, **TODO)])
def test_release_starts_the_unblocked_issue(run, blocked):
    assert run("release", 4, release_api(blocked))[1] == [[*START, "-f", "issue=5"]]


@pytest.mark.parametrize(
    "api",
    [
        release_api(issue(5, **DRAFT)),
        release_api(issue(5, labels=["manual"])),
        release_api(issue(5, state="closed")),
        release_api(issue(5), blockers=[issue(3)]),
    ],
    ids=["draft", "manual", "closed", "still blocked"],
)
def test_release_leaves_other_issues_alone(run, api):
    assert run("release", 4, api)[1] == []


def test_release_only_comments_when_the_blocker_was_not_done(run):
    calls = run("release", 4, release_api(issue(5), reason="not_planned"))[1]

    assert [call[:3] for call in calls] == [["issue", "comment", "5"]]


def test_release_does_nothing_when_nothing_was_blocked(run):
    api = {f"{PREFIX}/4/dependencies/blocking?per_page=100": []}

    assert run("release", 4, api) == ("", [])
