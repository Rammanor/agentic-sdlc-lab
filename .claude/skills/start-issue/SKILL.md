---
name: start-issue
description: Take a GitHub issue from plan to reviewed pull request. Use when asked to start or work on an issue.
argument-hint: <issue number>
---

Work on GitHub issue $ARGUMENTS. Explain the reason for each step briefly.

1. Update `main`, then read the issue and the spec it refers to.
2. Propose a short plan and wait for approval.
3. Create a branch named `<issue number>-<short-name>`.
4. Write tests for each acceptance criterion and run them to see them fail.
5. Implement until `scripts/check.sh` passes.
6. Commit, push and open a PR that says `Closes #<issue number>`.
7. Confirm CI passes.
8. Run a code review on the PR and report the findings. The user decides which to fix.

Never merge the PR.
