# 0008: Require approval only for protected files

Status: Accepted (2026-12-29). Changes the approval rules in 0004 and 0006.

## Context
Approving every plan and PR is slow for small changes.

## Decision
`.github/CODEOWNERS` lists the protected files. The approval ruleset requires
the owner's review only for those. Agent PRs merge automatically after the
required check and the automatic review, with all threads resolved. An
unattended run continues past its plan when no protected file is involved.

## Alternatives
- Keep approving everything: safer, slower.
- Approval-free but merged by hand: keeps one look at every change.

## Consequences
Changes to `app/`, `tests/` and docs outside `docs/specs/` can reach `main`
unread, with tests written by the same agent. The review only blocks through
inline comment threads. The plan rule is an instruction; the ruleset is the
enforcement. The manual deploy is the last human step.
