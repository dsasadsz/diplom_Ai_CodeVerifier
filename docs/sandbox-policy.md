# PB-2 configuration evidence

**Partial.** The [policy](../backend/app/sandbox/policy.py) produces Docker options. There is no execution adapter, runner image or test endpoint. No generated or submitted code was run.

## Verification

The [offline tests](../tests/sandbox/test_policy.py) verify the allowed options and reject invalid resource values. A separate local check used Docker Engine 29.9.3 on Linux containers. Docker created a stopped container from the existing local `ai-codeverifier-api:latest` image with pulls and health checks disabled. This image was only a configuration fixture. Inspection returned `created` and the temporary container was removed.

| PB-2 requirement | Observed configuration | Runtime result |
| --- | --- | --- |
| Network isolation | `NetworkMode=none` | Pending |
| Non-root identity | `Config.User=65532:65532` | Pending |
| Filesystem restrictions | Read-only root and 16 MiB `/tmp` with `noexec,nosuid,nodev` | Pending |
| Execution deadline | Policy default of 10 seconds only | No controller yet |
| Memory bound | Memory and combined memory/swap both 268435456 bytes | Pending |
| Process bound | `PidsLimit=64` | Pending |
| No Docker socket | No binds or volume mounts | Pending |

Inspection also returned one CPU, all capabilities dropped and `no-new-privileges`. These observations establish what Docker stored during creation. They do not measure runtime isolation. There are no verified vulnerability findings to rank.

## Implementation priorities

1. **Block execution until lifecycle management exists.** Require a host-side deadline, cancellation handling and guaranteed cleanup for the specific container. Fail closed if Docker is unavailable or limits cannot be applied.
2. **Keep the runtime separate from the API.** Use dedicated approved runner images, fixed commands, capped output and no inherited application credentials. Do not accept Docker flags, images or host paths from request data.
3. **Record infrastructure failures separately.** A timeout, unavailable runtime or incomplete cleanup must never become a passing test result. Keep the full execution path disabled until its controls have been verified.
