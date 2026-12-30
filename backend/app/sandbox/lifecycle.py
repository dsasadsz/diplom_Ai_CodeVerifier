"""Internal lifecycle checks only. No application input or generated code."""

import re
import subprocess
from time import monotonic
from uuid import uuid4

from .policy import SandboxPolicy

CHECK_LABEL = "ai-codeverifier.check"
NAME_PREFIX = "aicv-check-"


class SandboxError(RuntimeError):
    """An infrastructure failure, never a successful test result."""


class DeadlineExceeded(SandboxError):
    """The host deadline for starting and waiting expired."""


def _docker(*args: str, timeout: float = 10) -> str:
    try:
        result = subprocess.run(
            ["docker", *args], timeout=timeout, check=True, text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        if args[0] in ("start", "wait"):
            raise DeadlineExceeded("Container deadline exceeded") from None
        raise SandboxError(f"Docker {args[0]} timed out") from None
    except (OSError, subprocess.CalledProcessError):
        raise SandboxError(f"Docker {args[0]} failed") from None
    return result.stdout.strip()


def _remaining(deadline: float) -> float:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise DeadlineExceeded("Container deadline exceeded")
    return remaining


def _cleanup(container_id: str, label: str) -> None:
    # A cancelled create can leave a stopped container before its ID reaches us.
    if not re.fullmatch("[0-9a-f]{64}", container_id):
        container_id = _docker("ps", "--all", "--quiet", "--no-trunc", "--filter", f"label={label}")
        if not container_id:
            return
        if not re.fullmatch("[0-9a-f]{64}", container_id):
            raise SandboxError("Cannot identify a unique container for cleanup")
    if _docker("rm", "--force", "--volumes", container_id) != container_id:
        raise SandboxError("Docker removal was not confirmed")


def check(image_id: str, policy: SandboxPolicy = SandboxPolicy(), *, delayed: bool = False) -> int:
    """Run a fixed diagnostic on a trusted local image selected by the operator.

    The execution budget begins just before start. Creation and cleanup each
    have independent CLI timeouts so an expired budget cannot skip removal.
    """
    if not re.fullmatch("sha256:[0-9a-f]{64}", image_id):
        raise ValueError("Expected a full local image ID")
    run_id = uuid4().hex
    label = f"{CHECK_LABEL}={run_id}"
    command = ("/bin/sleep", image_id, "3") if delayed else ("/bin/true", image_id)
    container_id = ""
    try:
        container_id = _docker(
            "create", "--pull=never", "--no-healthcheck", "--log-driver=none",
            "--name", NAME_PREFIX + run_id, "--label", label,
            *policy.docker_options(), "--entrypoint", *command,
        )
        if not re.fullmatch("[0-9a-f]{64}", container_id):
            raise SandboxError("Docker returned an invalid container ID")
        deadline = monotonic() + policy.timeout_seconds
        _docker("start", container_id, timeout=_remaining(deadline))
        status = _docker("wait", container_id, timeout=_remaining(deadline))
        _remaining(deadline)
        if not re.fullmatch("[0-9]{1,3}", status) or int(status) > 255:
            raise SandboxError("Invalid container exit status")
        return int(status)
    finally:
        _cleanup(container_id, label)
