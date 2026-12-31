# Operations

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

## Moving from the old name

Releases up to `v0.3.0` ran under the project name `agentic-sdlc-lab`. Before
the first deploy as `ai-lab`, stop the old containers, which hold port 8000:

```sh
sudo docker compose --project-name agentic-sdlc-lab down    # no -v: that deletes its data
```

Tasks start empty under the new name. The old ones stay in the
`agentic-sdlc-lab_tasks-data` volume.

## Error reporting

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
   ERROR_REPORT_REPO=Rammanor/ai-lab
   ```

3. Run `chmod 600 .env`, so other users cannot read the token.
4. Deploy a tag that includes error reporting.

To turn it off, remove the lines and deploy again. When the token expires, the
logs show `Could not report an error to GitHub: HTTP 401`; replace it and deploy
again.
