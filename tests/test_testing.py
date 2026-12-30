import asyncio
import io
import subprocess
import tarfile

import httpx
import pytest

from backend.app.api import testing
from backend.app.main import app
from backend.app.sandbox import adapter
from backend.app.sandbox.lifecycle import SandboxError
from backend.app.sandbox.policy import SandboxPolicy

CID = "a" * 64
IMAGE = "sha256:" + "b" * 64


def submit(**changes):
    async def post():
        data = {"language": "python", "code": "sample code", "tests": "sample tests", **changes}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/test", json=data)

    return asyncio.run(post())


@pytest.fixture
def engine(monkeypatch):
    calls = []
    inputs = []
    state = {"inspect": "exited 0 false", "output": b"ok", "timeout": False}

    def docker(*args, **kwargs):
        calls.append(args)
        if args[0] == "image":
            return IMAGE
        if args[0] == "inspect":
            return state["inspect"]
        return CID

    def attach(container_id, archive, timeout):
        assert container_id == CID and 0 < timeout <= 10
        inputs.append(archive)
        if state["timeout"]:
            raise subprocess.TimeoutExpired("docker", timeout)
        return state["output"]

    def cleanup(cid, label):
        calls.append(("cleanup", cid, label))

    monkeypatch.setattr(adapter, "_docker", docker)
    monkeypatch.setattr(adapter, "_attach", attach)
    monkeypatch.setattr(adapter, "_cleanup", cleanup)
    return calls, inputs, state


@pytest.mark.parametrize(("language", "names"), [
    ("python", ["solution.py", "test_solution.py"]),
    ("javascript", ["solution.js", "solution.test.js"]),
])
def test_submission_envelope(engine, language, names):
    calls, inputs, _ = engine
    response = submit(language=language, code="текст", tests="test data")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "passed" and body["output"] == "ok"
    assert body["duration_ms"] >= 0
    assert f"aicv-{language}:1" in calls[0]
    create = calls[1]
    assert create[0] == "create" and create[-1] == IMAGE
    assert "--interactive" in create and "--pull=never" in create
    assert all(flag in create for flag in SandboxPolicy().docker_options())
    assert "текст" not in repr(calls) and "test data" not in repr(calls)
    assert calls[-1][:2] == ("cleanup", CID)
    with tarfile.open(fileobj=io.BytesIO(inputs[0])) as archive:
        assert archive.getnames() == names
        assert [archive.extractfile(f).read().decode() for f in names] == ["текст", "test data"]


@pytest.mark.parametrize("data", [
    {"language": "java"}, {"code": "  "}, {"tests": ""}, {"image": "custom"},
    {"tests": "x" * 65537}, {"code": "x" * 65537}, {"tests": "x\x00"},
])
def test_invalid_request_never_starts_docker(engine, data):
    response = submit(**data)
    assert response.status_code == 422
    assert "sample code" not in response.text
    assert engine[0] == []


def test_failure_output(engine):
    engine[2].update(inspect="exited 1 false", output=b"assertion failed")
    body = submit().json()
    assert body["status"] == "failed" and body["output"] == "assertion failed"


def test_timeout_includes_cleanup(engine):
    engine[2]["timeout"] = True
    assert submit().json()["status"] == "timeout"
    assert engine[0][-1][0] == "cleanup"


@pytest.mark.parametrize("state", ["exited 0 true", "running 0 false", "exited 125 false", ""])
def test_infrastructure_errors(engine, state):
    engine[2]["inspect"] = state
    assert submit().status_code == 503
    assert engine[0][-1][0] == "cleanup"


def test_cleanup_failure_cannot_pass(engine, monkeypatch):
    def fail(*args):
        raise SandboxError("private diagnostic")

    monkeypatch.setattr(adapter, "_cleanup", fail)
    response = submit()
    assert response.status_code == 503 and "private diagnostic" not in response.text


def test_docker_unavailable(engine, monkeypatch):
    def unavailable(*args):
        raise SandboxError("private diagnostic")

    monkeypatch.setattr(adapter, "_docker", unavailable)
    response = submit()
    assert response.status_code == 503 and "private diagnostic" not in response.text
    assert not engine[1]


def test_concurrency_limit(engine, monkeypatch):
    from threading import BoundedSemaphore

    slot = BoundedSemaphore(1)
    monkeypatch.setattr(testing, "slots", slot)
    with slot:
        assert submit().status_code == 429
    assert not engine[0]
