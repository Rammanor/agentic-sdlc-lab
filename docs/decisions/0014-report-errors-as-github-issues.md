# 0014: Report unexpected errors as GitHub issues

Status: Accepted (2026-12-30)

## Context
Issue #60: an unexpected error was only visible to someone reading the logs. It
should become a bug issue, in a public repository, without leaking request data
or starting an agent unprompted.

## Decision
- Errors are caught by the existing `except Exception` in `log_requests`, so 4xx
  responses, the 503 from `/health` and startup failures are not reported.
- Reporting needs `ERROR_REPORT_TOKEN` and `ERROR_REPORT_REPO`, read for each
  error. `GITHUB_TOKEN` and `GITHUB_REPOSITORY` are not used, because Actions and
  `gh` use those names.
- Two errors are the same if they have the same exception type and location: the
  innermost frame in `app/`, or the innermost frame of all if none is. The route
  is not part of it.
- A hash of both goes in a hidden comment in the issue body. All open issues are
  searched for it, not only those labelled `bug`, because the label can be
  removed. Pull requests are ignored. After the issue is closed, a new one is
  filed.
- GitHub is contacted at most once per 10 minutes for the same error.
- At most 5 issues are filed in a rolling hour, counted both in memory and on
  GitHub, so restarts do not reset it. Errors over the limit are dropped.
- A single background thread sends reports, so duplicate checks cannot race.
  The text is built before queueing.
- If an issue is not created as Draft, reporting stops until restart. Otherwise
  every report could start the planning agent.
- Only the type or HTTP code of a failure is logged, because a message can
  contain the token. There are no retries.
- Redirects are not followed, because `urllib` would resend the token.
- Paths are shortened to `app/...`, the part after `site-packages/`, or the file
  name.
- `scripts/deploy.sh` passes `.env` to Compose with `--env-file`.

## Alternatives
Sentry or a similar service: another account and dependency. `httpx`: not a
runtime dependency, and `urllib` is enough. Keeping the list of reported errors
in SQLite: the database may be what is failing. Passing the token in the `sudo`
arguments: `ps` shows them and sudo logs them.

## Consequences
A release that moves the failing line files a new issue for the same error.
Errors over the limit are only in the logs. Reports still queued when the app
stops may be lost. Issue statuses are a GitHub preview, and reporting stops
itself if they change. A renamed repository shows up as `HTTP 301` in the logs.
Anything that can read the owner's files, including a local agent, can read
`.env`.
