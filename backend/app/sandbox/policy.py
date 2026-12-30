"""Docker creation options only. This module never launches a process."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SandboxPolicy:
    """Resource ceilings for a single future test run. Callers may tighten them."""

    timeout_seconds: int = 10
    memory_mib: int = 256
    cpu_millis: int = 1000
    process_limit: int = 64
    tmp_mib: int = 16

    def __post_init__(self) -> None:
        for name, lower, upper in (
            ("timeout_seconds", 1, 10),
            ("memory_mib", 6, 256),
            ("cpu_millis", 10, 1000),
            ("process_limit", 1, 64),
            ("tmp_mib", 1, min(16, self.memory_mib)),
        ):
            value = getattr(self, name)
            if type(value) is not int or not lower <= value <= upper:
                raise ValueError(f"{name} must be an integer from {lower} to {upper}")

    def docker_options(self) -> tuple[str, ...]:
        """The host-side controller must separately enforce timeout_seconds."""
        memory = f"{self.memory_mib}m"
        return (
            "--network", "none",
            "--user", "65532:65532",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--memory", memory,
            "--memory-swap", memory,
            "--cpus", f"{self.cpu_millis / 1000:.3f}",
            "--pids-limit", str(self.process_limit),
            "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={self.tmp_mib}m",
        )
