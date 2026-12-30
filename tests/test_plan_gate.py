import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "plan_gate.py"


def plan(*paths: str) -> str:
    listing = "\n".join(f"- {path}" for path in paths)
    return f"## Plan\nDo it.\n\n<!-- plan-files -->\n{listing}\n<!-- /plan-files -->\n"


def is_safe(body: str) -> bool:
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=body,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode in (0, 1), result.stderr
    return result.returncode == 0


def test_ordinary_files_are_safe() -> None:
    assert is_safe(plan("app/main.py", "`tests/test_tasks.py`", "README.md"))


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/ci.yml",
        "scripts/check.sh",
        "scripts",
        ".claude/settings.json",
        "tests/conftest.py",
        "CLAUDE.md",
        "claude.md",
        "docs/specs/task-tracker.md",
        "pyproject.toml",
        "uv.lock",
        "Dockerfile",
    ],
)
def test_protected_files_are_not_safe(path: str) -> None:
    assert not is_safe(plan("app/main.py", path))


@pytest.mark.parametrize(
    "path",
    ["app/../CLAUDE.md", "./CLAUDE.md", "/etc/passwd", "app/*.py", "app/", "a b.py"],
)
def test_unclear_paths_are_not_safe(path: str) -> None:
    assert not is_safe(plan(path))


@pytest.mark.parametrize(
    "body",
    [
        "",
        "A plan with no file list.",
        plan(),
        plan("app/main.py") + plan("app/db.py"),
        "<!-- plan-files -->\napp/main.py\n<!-- /plan-files -->",
    ],
)
def test_missing_or_malformed_list_is_not_safe(body: str) -> None:
    assert not is_safe(body)
