#!/usr/bin/env bash
# Deploy a tagged release. Builds from the tag, not from the working folder.
# Run as yourself: it asks for sudo only to talk to Docker.
set -euo pipefail
cd "$(dirname "$0")/.."

tag="${1:-}"
if ! git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null; then
  echo "usage: scripts/deploy.sh <tag>. Existing tags:" >&2
  git tag >&2
  exit 1
fi

release="$(mktemp -d)"
trap 'rm -rf "$release"' EXIT
git archive "refs/tags/$tag" | tar -x -C "$release"

# Settings such as the error reporting token go in as a file, because sudo logs
# its command line.
env_file=()
if [ -f .env ]; then
  env_file=(--env-file "$PWD/.env")
fi

# A fixed project name keeps every release on the same data volume.
sudo env APP_VERSION="$tag" docker compose --project-name agentic-sdlc-lab \
  "${env_file[@]}" -f "$release/compose.yaml" up --detach --build --wait

echo "Deployed $tag"
