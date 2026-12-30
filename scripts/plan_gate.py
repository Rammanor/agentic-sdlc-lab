"""Decide whether an agent's plan may be built without the owner's approval.

Reads the plan comment on stdin. Exits 0 if none of the files it lists is matched
by .github/CODEOWNERS, and 1 otherwise, including whenever that cannot be told.
"""

import re
import sys
from pathlib import Path

CODEOWNERS = Path(__file__).parent.parent / ".github" / "CODEOWNERS"
BLOCK = re.compile(r"<!-- plan-files -->(.*?)<!-- /plan-files -->", re.DOTALL)
ENTRY = re.compile(r"- `?([A-Za-z0-9._/-]+)`?")


def listed_files(body: str) -> list[str] | None:
    """Return the plan's file list, or None if it is missing or unclear."""
    blocks = BLOCK.findall(body)
    if len(blocks) != 1:
        return None
    files = []
    for line in blocks[0].strip().splitlines():
        entry = ENTRY.fullmatch(line.strip())
        if entry is None or any(
            part in ("", ".", "..") for part in entry[1].split("/")
        ):
            return None
        files.append(entry[1])
    return files or None


def is_protected(path: str, pattern: str) -> bool:
    # Ignoring case errs towards asking the owner.
    path, pattern = path.casefold(), pattern.casefold()
    # Wildcards are not understood here, so they protect everything.
    if any(char in pattern for char in "*?[!\\"):
        return True
    name = pattern.strip("/")
    if "/" in pattern.rstrip("/"):  # anchored at the repository root
        return path == name or path.startswith(f"{name}/")
    return name in path.split("/")


def main() -> int:
    files = listed_files(sys.stdin.read())
    patterns = [
        line.split()[0]
        for line in CODEOWNERS.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if files is None or not patterns:
        return 1
    return int(any(is_protected(f, p) for f in files for p in patterns))


if __name__ == "__main__":
    sys.exit(main())
