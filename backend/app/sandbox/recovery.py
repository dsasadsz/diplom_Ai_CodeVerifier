"""Explicit recovery of one stopped lifecycle diagnostic after interruption."""

import argparse
import re

from .lifecycle import CHECK_LABEL, NAME_PREFIX, SandboxError, _docker


def recover(container_id: str) -> bool:
    """Return False if no matching labeled container exists in this Docker context."""
    if not re.fullmatch("[0-9a-f]{64}", container_id):
        raise ValueError("Provide one full 64-character lowercase Docker container ID")

    row = _docker(
        "ps", "--all", "--no-trunc", "--filter", f"id={container_id}",
        "--filter", f"label={CHECK_LABEL}", "--format",
        '{{.ID}} {{.Names}} {{.Label "' + CHECK_LABEL + '"}} {{.State}}',
    )
    if not row:
        return False

    fields = row.split()
    if len(fields) != 4:
        raise SandboxError("Ambiguous diagnostic metadata")
    actual_id, name, run_id, state = fields
    if (
        actual_id != container_id
        or not re.fullmatch("[0-9a-f]{32}", run_id)
        or name != NAME_PREFIX + run_id
    ):
        raise SandboxError("Container identity does not match a lifecycle diagnostic")
    if state not in {"created", "exited"}:
        raise SandboxError("Only created or exited diagnostics can be removed")

    # Do not force removal if another process starts it after the lookup.
    if _docker("rm", container_id) != container_id:
        raise SandboxError("Docker removal was not confirmed")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("container_id", help="Full ID of a known abandoned diagnostic")
    args = parser.parse_args()
    try:
        removed = recover(args.container_id)
    except (ValueError, SandboxError) as exc:
        parser.exit(1, f"Recovery failed: {exc}\n")
    print("Removed diagnostic." if removed else "No matching labeled diagnostic found.")


if __name__ == "__main__":
    main()
