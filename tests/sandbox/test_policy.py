import pytest

from backend.app.sandbox.policy import SandboxPolicy


def test_default_options_are_a_closed_list():
    # No image, command, host paths or user-controlled Docker flags.
    assert SandboxPolicy().docker_options() == (
        "--network", "none",
        "--user", "65532:65532",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "256m",
        "--memory-swap", "256m",
        "--cpus", "1.000",
        "--pids-limit", "64",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",
    )


def test_tighter_resources_keep_fixed_controls():
    policy = SandboxPolicy(
        timeout_seconds=3, memory_mib=128, cpu_millis=250, process_limit=16, tmp_mib=8
    )
    options = policy.docker_options()
    assert options[:9] == SandboxPolicy().docker_options()[:9]
    assert options[9:] == (
        "--memory", "128m", "--memory-swap", "128m", "--cpus", "0.250",
        "--pids-limit", "16", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=8m",
    )
    assert policy.timeout_seconds == 3
    assert SandboxPolicy().timeout_seconds == 10


@pytest.mark.parametrize("invalid", [
    {"timeout_seconds": 0}, {"timeout_seconds": 11}, {"memory_mib": 257},
    {"memory_mib": 0}, {"cpu_millis": 0}, {"cpu_millis": 1001},
    {"process_limit": -1}, {"process_limit": 65}, {"tmp_mib": 0}, {"tmp_mib": 17},
    {"tmp_mib": 129, "memory_mib": 128}, {"timeout_seconds": True},
    {"process_limit": "64"}, {"cpu_millis": 0.5},
])
def test_invalid_limits_are_rejected(invalid):
    with pytest.raises(ValueError):
        SandboxPolicy(**invalid)
