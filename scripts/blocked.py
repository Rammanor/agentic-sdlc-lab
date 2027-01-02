"""Hold blocked issues back from the agents, and start them once released.

Usage: blocked.py gate <issue>     prints plan, code or none
       blocked.py release <issue>  after <issue> closed, starts what it blocked

"Blocked by" is GitHub's own issue link. A blocker releases only when it is
closed as completed.
"""

import json
import os
import subprocess
import sys
from typing import Any

BACKLOG_STATUS_ID = 2


def gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], check=True, capture_output=True, text=True
    ).stdout


def get(path: str) -> Any:
    return json.loads(gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"))


def comment(number: int, body: str) -> None:
    repo = os.environ["GITHUB_REPOSITORY"]
    gh("issue", "comment", str(number), "--repo", repo, "--body", body)


def wanted_action(issue: dict[str, Any]) -> str:
    """What the agents would do with this issue if nothing blocked it."""
    labels = {label["name"].casefold() for label in issue["labels"]}
    if issue["state"] != "open" or "manual" in labels:
        return "none"
    status = issue.get("status") or {}
    if status.get("id") == BACKLOG_STATUS_ID:
        return "plan"
    return "code" if status.get("category") == "planned" else "none"


def blockers(number: int) -> list[str]:
    found = get(f"issues/{number}/dependencies/blocked_by?per_page=100")
    return [
        f"#{blocker['number']}"
        for blocker in found
        if blocker["state"] != "closed" or blocker["state_reason"] != "completed"
    ]


def gate(number: int) -> None:
    action = wanted_action(get(f"issues/{number}"))
    if action != "none" and (waiting := blockers(number)):
        comment(
            number,
            f"Waiting on {', '.join(waiting)}. This starts once every blocker is "
            "closed as completed.",
        )
        action = "none"
    print(action)


def release(number: int) -> None:
    repo = os.environ["GITHUB_REPOSITORY"]
    blocked = [
        issue["number"]
        for issue in get(f"issues/{number}/dependencies/blocking?per_page=100")
        if issue["state"] == "open" and issue["repository_url"].endswith(f"/{repo}")
    ]
    if not blocked:
        return
    completed = get(f"issues/{number}")["state_reason"] == "completed"
    for other in blocked:
        if not completed:
            comment(
                other,
                f"#{number} was closed without being completed, so this stays "
                "blocked. Remove the link if it should go ahead.",
            )
        elif wanted_action(get(f"issues/{other}")) != "none" and not blockers(other):
            # A status change made with the workflow's token starts nothing.
            gh(
                "workflow", "run", "claude-agents.yml",
                "--repo", repo, "-f", f"issue={other}",
            )  # fmt: skip


if __name__ == "__main__":
    {"gate": gate, "release": release}[sys.argv[1]](int(sys.argv[2]))
