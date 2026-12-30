import subprocess

import pytest

from backend.app.sandbox import lifecycle
from backend.app.sandbox.policy import SandboxPolicy

IMAGE = "sha256:" + "a" * 64
CID = "b" * 64


@pytest.fixture
def docker(monkeypatch):
    calls = []
    answers = {"create": CID, "start": CID, "wait": "0", "rm": CID, "ps": ""}

    def fake_run(argv, *, timeout, **kwargs):
        assert argv[0] == "docker"
        assert timeout > 0
        calls.append((argv[1:], timeout))
        result = answers[argv[1]]
        if isinstance(result, BaseException):
            raise result
        return subprocess.CompletedProcess(argv, 0, stdout=result + "\n")

    monkeypatch.setattr(subprocess, "run", fake_run)
    return calls, answers


def test_success_requires_scoped_removal(docker):
    calls, _ = docker
    assert lifecycle.check(IMAGE) == 0
    assert [args[0] for args, _ in calls] == ["create", "start", "wait", "rm"]
    create = calls[0][0]
    assert create[-3:] == ["--entrypoint", "/bin/true", IMAGE]
    assert all(flag in create for flag in SandboxPolicy().docker_options())
    assert "--no-healthcheck" in create and "--pull=never" in create
    assert calls[-1][0] == ["rm", "--force", "--volumes", CID]


def test_start_and_wait_share_deadline(docker, monkeypatch):
    calls, _ = docker
    clock = iter([100, 100.5, 101.5, 101.9])
    monkeypatch.setattr(lifecycle, "monotonic", lambda: next(clock))
    lifecycle.check(IMAGE, SandboxPolicy(timeout_seconds=2), delayed=True)
    assert calls[0][0][-4:] == ["--entrypoint", "/bin/sleep", IMAGE, "3"]
    assert calls[1][1] == 1.5
    assert calls[2][1] == 0.5


@pytest.mark.parametrize("stage", ["start", "wait"])
def test_timeout_removes_container(docker, stage):
    calls, answers = docker
    answers[stage] = subprocess.TimeoutExpired("docker", 1)
    with pytest.raises(lifecycle.DeadlineExceeded):
        lifecycle.check(IMAGE)
    assert calls[-1][0] == ["rm", "--force", "--volumes", CID]


def test_interruption_runs_cleanup(docker):
    calls, answers = docker
    answers["wait"] = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        lifecycle.check(IMAGE)
    assert calls[-1][0][-1] == CID and calls[-1][0][0] == "rm"


def test_lost_create_response_reconciles_by_unique_label(docker):
    calls, answers = docker
    answers.update(create=subprocess.TimeoutExpired("docker", 5), ps=CID)
    with pytest.raises(lifecycle.SandboxError):
        lifecycle.check(IMAGE)
    create, lookup, remove = [args for args, _ in calls]
    label = create[create.index("--label") + 1]
    assert lookup[0] == "ps" and f"label={label}" in lookup
    assert remove == ["rm", "--force", "--volumes", CID]


def test_unknown_id_never_started_or_removed(docker):
    calls, answers = docker
    answers.update(create="unknown", ps=CID + "\n" + "c" * 64)
    with pytest.raises(lifecycle.SandboxError):
        lifecycle.check(IMAGE)
    assert [args[0] for args, _ in calls] == ["create", "ps"]


@pytest.mark.parametrize("stage", ["create", "start", "wait", "rm"])
def test_infrastructure_errors_cannot_report_success(docker, stage):
    calls, answers = docker
    answers[stage] = subprocess.CalledProcessError(1, "docker", stderr="private diagnostic")
    with pytest.raises(lifecycle.SandboxError) as info:
        lifecycle.check(IMAGE)
    assert "private diagnostic" not in str(info.value)
    if stage != "create":
        assert calls[-1][0][0] == "rm"


def test_nonzero_exit_is_preserved(docker):
    _, answers = docker
    answers["wait"] = "7"
    assert lifecycle.check(IMAGE) == 7


def test_tag_rejected_before_docker(docker):
    calls, _ = docker
    with pytest.raises(ValueError):
        lifecycle.check("some-image:latest")
    assert not calls


@pytest.mark.parametrize("stage", ["wait", "rm"])
def test_invalid_result_does_not_count_as_completion(docker, stage):
    _, answers = docker
    answers[stage] = ""
    with pytest.raises(lifecycle.SandboxError):
        lifecycle.check(IMAGE)


def test_expired_start_budget_skips_wait(docker, monkeypatch):
    calls, _ = docker
    clock = iter([0, 0.1, 10.1])
    monkeypatch.setattr(lifecycle, "monotonic", lambda: next(clock))
    with pytest.raises(lifecycle.DeadlineExceeded):
        lifecycle.check(IMAGE)
    assert [args[0] for args, _ in calls] == ["create", "start", "rm"]


def test_cleanup_failure_takes_precedence_over_timeout(docker):
    _, answers = docker
    answers["wait"] = subprocess.TimeoutExpired("docker", 1)
    answers["rm"] = subprocess.CalledProcessError(1, "docker")
    with pytest.raises(lifecycle.SandboxError, match="rm failed"):
        lifecycle.check(IMAGE)
