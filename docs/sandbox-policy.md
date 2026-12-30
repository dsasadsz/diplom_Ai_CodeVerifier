# PB-2 configuration evidence

**Partial isolation evidence.** The [policy](../backend/app/sandbox/policy.py) supplies Docker options to the [submission runner](../backend/app/sandbox/adapter.py) and [diagnostics](../backend/app/sandbox/lifecycle.py). Functional checks cover both test frameworks. The table below tracks separate runtime controls.

## Submission runs

The [test endpoint](../README.md#run-editable-tests) selects a local image by language and resolves the tag to an image ID before creation. Each run uses the policy below, an empty temporary filesystem, disabled health checks and no container log driver. The API constructs a two-file archive with fixed paths and sends it via stdin. No host source folder, credentials or Docker socket are mounted.

Two slots are available per API process. The attached start command has a 10-second timeout. Image lookup, creation, inspection and cleanup have separate timeouts. The result includes total elapsed time and the first 16 KiB of combined output with an ellipsis for truncation. A failed Docker command or unconfirmed cleanup yields HTTP 503. The runner does not fall back to the host.

| Live case | Observed outcome |
| --- | --- |
| Python addition, correct and incorrect assertions | pytest passed and failed respectively |
| JavaScript addition, correct and incorrect expectations | Jest passed and failed respectively |
| Browser generation to Python test form | Live generated addition function passed two assertions inside Docker |
| Fixed 12-second delay in a Python test | Timeout after 10.56 seconds including cleanup |
| Long test report | Failure retained, output truncated, no submission containers left |

Use this for local practice only. The test framework shares a container with the solution and user-supplied tests, so its exit status is unsuitable for authoritative grading. Cleanup runs in a finally block. A host crash or Docker outage can leave a submission container behind. The diagnostic recovery command deliberately excludes submissions.

## Verification

The [offline tests](../tests/sandbox/test_policy.py) verify the allowed options and reject invalid resource values. A separate local check used Docker Engine 29.9.3 on Linux containers. Docker created a stopped container from the existing local `ai-codeverifier-api:latest` image with pulls and health checks disabled. This image was only a configuration fixture. Inspection returned `created` and the temporary container was removed.

| PB-2 requirement | Observed configuration | Runtime result |
| --- | --- | --- |
| Network isolation | `NetworkMode=none` | Pending |
| Non-root identity | `Config.User=65532:65532` | Pending |
| Filesystem restrictions | Read-only root and 16 MiB `/tmp` with `noexec,nosuid,nodev` | Pending |
| Execution deadline | 10 seconds by default, shared by start and wait | A three-second sleep exceeded a one-second deadline and was removed |
| Memory bound | Memory and combined memory/swap both 268435456 bytes | Pending |
| Process bound | `PidsLimit=64` | Pending |
| No Docker socket | No binds or volume mounts | Pending |

Inspection also returned one CPU, all capabilities dropped and `no-new-privileges`. These observations establish what Docker stored during creation. They do not measure runtime isolation. There are no verified vulnerability findings to rank.

## Lifecycle verification on 2026-12-31

The live checks used the local Linux image `ai-codeverifier-api:latest` resolved to its full image ID. The image declared no volumes. The check replaced the application entrypoint, disabled image pulls, health checks and logs, and used the policy above. Each run used a new container. The measured totals include creation and removal.

| Fixed command | Execution budget | Observed result | Total elapsed | New containers left |
| --- | --- | --- | --- | --- |
| `/bin/true` | 10 s | Exit 0 | 0.77 s | 0 |
| `/bin/sleep 3` | 10 s | Exit 0 | 3.64 s | 0 |
| `/bin/sleep 3` | 1 s | Deadline exceeded | 1.38 s | 0 |

The host uses a monotonic deadline. Cleanup runs on success, timeout and interruption. It targets the full container ID. If creation loses its response, a unique per-run label allows a lookup. Ambiguous matches stop cleanup. A removal failure takes precedence over a successful result or timeout. The [offline tests](../tests/sandbox/test_lifecycle.py) simulate interruption and Docker failures.

The deadline applies to start and wait. Creation, lookup and removal have separate CLI timeouts. Docker outages, a late create response or termination of the host process can still leave resources behind.

## Manual recovery

The [recovery command](../README.md#recover-an-interrupted-diagnostic) is for an operator who knows the original controller has stopped. It queries the active Docker context for one full ID and the diagnostic label. The name must match `aicv-check-` plus the same 32 hexadecimal characters stored in `ai-codeverifier.check`. The command uses plain `docker rm` on that ID, without force or volume removal.

Two temporary Docker fixtures verified recovery. The command removed the first fixture in the created state. It refused the second while its three-second sleep was running. The sleep exited with status 0, then removal succeeded. Repeating both removals found no matching diagnostic. Neither fixture remained.

The name and label identify diagnostics by convention. They do not establish ownership on an untrusted shared Docker daemon. Earlier unnamed diagnostics are outside the command's scope. No background process performs recovery. These checks exercised the container states directly. Host crashes and daemon outages were not induced.

## Remaining work

Keep access local pending authentication, runtime isolation verification and recovery for interrupted submission jobs. Preserve the separation between runner failures, test failures and deadlines when implementing repair.
