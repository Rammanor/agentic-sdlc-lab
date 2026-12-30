"""Run scripts/deploy.sh in a throwaway repository, with a fake sudo."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "deploy.sh"


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, repo / "scripts" / "deploy.sh")

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", "-C", repo, *identity, *args], check=True)

    git("init", "-q")
    (repo / "compose.yaml").write_text("released\n")
    git("add", ".")
    git("commit", "-qm", "release")
    git("tag", "v1.0.0")
    (repo / "compose.yaml").write_text("not released\n")

    # The fake records its arguments and the compose file it was pointed at.
    fake = tmp_path / "bin" / "sudo"
    fake.parent.mkdir()
    fake.write_text(
        "#!/usr/bin/env bash\n"
        f'echo "$@" > "{tmp_path}/args"\n'
        'while [ "$1" != "-f" ]; do shift; done\n'
        f'cp "$2" "{tmp_path}/compose"\n'
    )
    fake.chmod(0o755)
    return repo


def deploy(repo, *args):
    path = f"{repo.parent / 'bin'}{os.pathsep}{os.environ['PATH']}"
    return subprocess.run(
        [repo / "scripts" / "deploy.sh", *args],
        env={**os.environ, "PATH": path},
        check=False,
        capture_output=True,
        text=True,
    )


def test_deploys_the_tagged_files_not_the_working_folder(repo):
    result = deploy(repo, "v1.0.0")

    assert result.returncode == 0, result.stderr
    args = (repo.parent / "args").read_text()
    assert "APP_VERSION=v1.0.0" in args
    assert "--project-name agentic-sdlc-lab" in args
    assert (repo.parent / "compose").read_text() == "released\n"


@pytest.mark.parametrize("args", [[], ["v9.9.9"], ["HEAD"]])
def test_refuses_anything_but_an_existing_tag(repo, args):
    result = deploy(repo, *args)

    assert result.returncode != 0
    assert not (repo.parent / "args").exists()


def test_settings_reach_compose_as_a_file_not_on_the_command_line(repo):
    (repo / ".env").write_text("ERROR_REPORT_TOKEN=secret-token\n")

    result = deploy(repo, "v1.0.0")

    assert result.returncode == 0, result.stderr
    args = (repo.parent / "args").read_text()
    assert f"--env-file {repo / '.env'} " in args
    assert "secret-token" not in args + result.stdout + result.stderr


def test_deploys_without_a_settings_file(repo):
    result = deploy(repo, "v1.0.0")

    assert result.returncode == 0, result.stderr
    assert "--env-file" not in (repo.parent / "args").read_text()


@pytest.mark.parametrize("name", ["ERROR_REPORT_TOKEN", "ERROR_REPORT_REPO"])
def test_compose_passes_the_error_report_settings(name):
    compose = (SCRIPT.parent.parent / "compose.yaml").read_text()

    assert f"{name}: ${{{name}:-}}" in compose
