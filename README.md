# Agentic SDLC Lab

A practice project for learning a full agentic software development lifecycle.
The app (a small task tracker) is the vehicle; the process is the point.

## Roadmap

Each stage adds one capability. Finish its exit check before moving on.

| # | Stage | You learn | Exit check |
|---|-------|-----------|------------|
| 0 | Foundations | CLAUDE.md, permissions, GitHub setup | Repo on GitHub, `gh auth status` passes |
| 1 | Spec | Turning an idea into requirements with an agent | One approved spec in `docs/specs/` |
| 2 | Design and plan | Plan mode, decision records, issue breakdown | Issues with acceptance criteria |
| 3 | Build | Test-first implementation, branches, small PRs | First feature merged |
| 4 | Verify | CI in GitHub Actions, lint, types, tests | A failing check blocks a merge |
| 5 | Review | Agent code and security review, human approval | A real finding fixed before merge |
| 6 | Automate | Skills, hooks, subagents | A repeated step runs itself |
| 7 | Delegate | Agents triggered from issues and PRs | An issue becomes a reviewed PR |
| 8 | Release and operate | Deploy, logs, bug report to fix loop | A production bug fixed through the loop |

## Ground rules

- You approve specs, and any plan or PR that touches a file in
  `.github/CODEOWNERS`. Other changes can proceed and merge once checks pass.
- Every change starts from a spec or an issue.
- When the agent gets something wrong twice, fix the instructions, not just the code.

## Delegating issues to the agents

| Status | What happens |
|--------|--------------|
| Draft | Nothing. Write the issue here. |
| Backlog | A planning agent posts a plan. If it touches no protected file, the issue moves to Todo by itself. |
| Todo | A coding agent follows the plan and opens a pull request. |

If the plan touches a protected file, the issue stays in Backlog: move it to Todo
to approve, or to Draft and back to Backlog to plan again. GitHub puts new issues
in Backlog by default, so choose Draft if you are still writing.

Issues labelled `manual` are skipped by both agents. An explicit `@claude`
mention in a comment still works on them. See
[decision 0010](docs/decisions/0010-separate-planning-and-coding-agents.md).

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync                             # install dependencies
uv run uvicorn app.main:app         # run, then open http://127.0.0.1:8000/docs
scripts/check.sh                    # lint, formatting, types and tests
```

## Release and operate

The app runs in Docker on your machine at http://127.0.0.1:8000. These commands
need Docker, and `sudo` unless your user may use it.

```sh
git tag v0.1.0 && git push origin v0.1.0     # tag a release on an up-to-date main
scripts/deploy.sh v0.1.0                     # deploy it
curl http://127.0.0.1:8000/health            # shows the running version
sudo docker compose logs --tail 100          # requests and errors
```

To roll back, deploy the previous tag: `scripts/deploy.sh <previous tag>`.
Tasks stay in the `tasks-data` volume across releases. `docker compose down -v`
deletes that volume and every task.

### Error reporting

When the app hits an unexpected error (a 500), it can file a GitHub issue with
the label `bug` and the status Draft, so no agent acts on it until you move it.
The issue holds only the exception type, the request method and route template,
the app version and code locations. It never holds the exception message,
request body, query, headers or local variables; the full traceback stays in the
logs. Invalid input, unknown ids, other 4xx responses, an unhealthy `/health`
and failures at startup are not reported. There is at most one open issue per
error (exception type and code location) and at most 5 new issues per hour.

Reporting is off by default. To turn it on:

1. Create a fine-grained token for this repository only, with
   **Issues: Read and write** and an expiry date.
2. Put these lines in `.env` in the repository root:

   ```sh
   ERROR_REPORT_TOKEN=...
   ERROR_REPORT_REPO=Rammanor/agentic-sdlc-lab
   ```

3. Run `chmod 600 .env`, so other users cannot read the token.
4. Deploy a tag that includes error reporting.

To turn it off, remove the lines and deploy again. When the token expires, the
logs show `Could not report an error to GitHub: HTTP 401`; replace it and deploy
again.
