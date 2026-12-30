"""Run submissions only through the fixed, local Docker test images."""

import io
import re
import subprocess
import tarfile
from threading import Thread
from time import monotonic
from uuid import uuid4

from ..api.schemas import RunRequest, RunResult
from .lifecycle import SandboxError, _cleanup, _docker
from .policy import SandboxPolicy

FILES = {
    "python": ("solution.py", "test_solution.py"),
    "javascript": ("solution.js", "solution.test.js"),
}
OUTPUT_LIMIT = 16384


def _archive(request: RunRequest) -> bytes:
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for name, source in zip(FILES[request.language], (request.code, request.tests)):
            data = source.encode("utf-8")
            member = tarfile.TarInfo(name)
            member.size = len(data)
            member.mode = 0o600
            archive.addfile(member, io.BytesIO(data))
    return stream.getvalue()


def _attach(container_id: str, archive: bytes, timeout: float) -> bytes:
    # Drain continuously even after reaching the output limit. Never log the stream.
    output = bytearray()
    errors = []

    def feed(pipe):
        try:
            with pipe:
                pipe.write(archive)
        except OSError as exc:
            errors.append(exc)

    def drain(pipe):
        try:
            with pipe:
                while chunk := pipe.read(8192):
                    output.extend(chunk[:max(0, OUTPUT_LIMIT + 1 - len(output))])
        except OSError as exc:
            errors.append(exc)

    with subprocess.Popen(
        ["docker", "start", "--attach", "--interactive", container_id],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    ) as process:
        workers = [Thread(target=feed, args=(process.stdin,)), Thread(target=drain, args=(process.stdout,))]
        try:
            for worker in workers:
                worker.start()
            process.wait(timeout=timeout)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            for worker in workers:
                if worker.ident is not None:
                    worker.join()
    if errors:
        raise SandboxError("Incomplete Docker stream")
    return bytes(output)


def run_tests(request: RunRequest, policy: SandboxPolicy = SandboxPolicy()) -> RunResult:
    started = monotonic()
    image = _docker("image", "inspect", f"aicv-{request.language}:1", "--format", "{{.Id}}")
    if not re.fullmatch("sha256:[0-9a-f]{64}", image):
        raise SandboxError("Missing local runner image")
    label = f"ai-codeverifier.submission={uuid4().hex}"
    payload = _archive(request)
    cid = ""
    try:
        cid = _docker(
            "create", "--pull=never", "--no-healthcheck", "--log-driver=none",
            "--interactive", "--label", label, *policy.docker_options(), image,
        )
        if not re.fullmatch("[0-9a-f]{64}", cid):
            raise SandboxError("Unexpected container ID")
        try:
            data = _attach(cid, payload, policy.timeout_seconds)
        except subprocess.TimeoutExpired:
            status, output = "timeout", ""
        except OSError:
            raise SandboxError("Docker start failed") from None
        else:
            state = _docker("inspect", "--format",
                            "{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}", cid)
            if state not in {f"exited {n} false" for n in (0, 1, 2, 5)}:
                raise SandboxError("Incomplete test run")
            status = "passed" if state == "exited 0 false" else "failed"
            output = data[:OUTPUT_LIMIT].decode("utf-8", errors="replace")
            if len(data) > OUTPUT_LIMIT:
                output += "\n…"
    finally:
        _cleanup(cid, label)
    return RunResult(status=status, output=output, duration_ms=round((monotonic() - started) * 1000))
