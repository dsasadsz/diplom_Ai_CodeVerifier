# Project status

## In progress

- [Draft PR #6](https://github.com/dsasadsz/diplom_Ai_CodeVerifier/pull/6) on `feature/workspace-functionality` is ready for owner review. [Live and offline verification](#workspace-live-review) passed. No active edits. Merge requires owner approval.

## Done

### Workspace live review

On 2026-12-31, headless Chrome exercised [the live checklist](README.md#live-workspace-review-checklist) at PR head `4eb153a` via the loopback Workspace, OpenRouter `nvidia/nemotron-3.5-lightning:free` and Docker Desktop (Linux engine 29.9.3). Both runner images used UID/GID 65532. Only the isolated pytest and Jest containers executed submissions. No submission containers were present before or after verification.

The sample passed and the subtraction edit failed as expected in every row. Each initial Self-Repair pass used one run and zero calls. Each broken solution failed once and passed after one model call. Times below are in milliseconds. Run times come from the displayed reports. Generation time measures the browser action through completion, including polling.

| Layout and viewport | Language | Sample | Initial repair pass | Broken | Repair failed / passed | Generate | Generated test |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A 1440 x 900 | Python | 1781 | 1297 | 1094 | 1062 / 1265 | 4857 | 1140 |
| A 1440 x 900 | JavaScript | 2000 | 1782 | 1578 | 1531 / 1735 | 9402 | 1594 |
| B 320 x 720 | Python | 1110 | 1094 | 1047 | 1078 / 1125 | 6468 | 1031 |
| B 320 x 720 | JavaScript | 1516 | 1500 | 1750 | 2172 / 1469 | 23227 | 1532 |

- Verified locked editors, ordered reports, identical tests, restoration and cleared results. Generated addition code was highlighted and transferred exactly. All four generated submissions passed the sample tests. No page overflow was detected at the result checks. These are limited regression examples, not a benchmark.
- Review found that a one-run response could replace the source despite claiming no repair. A null response also displayed a connection error. The local fix checks the source against the run count and validates before reading any fields. Added cases to `tests/browser/workspace_smoke.py`.
- After the fix, a temporary Chrome harness rejected four malformed fixtures in each scenario without changing the editors. Live initial passes and one-call repairs passed again in all four scenarios. Repair run times in table order were 1406 / 1094, 1594 / 1594, 1093 / 1093 and 1594 / 1656 ms. The live run used Chrome directly.
- Final offline checks after the fix passed with 138 pytest tests and both JavaScript syntax checks. A temporary Python Playwright 1.66.1 install with Chrome 159 ran both checked-in browser suites. All four layout and viewport smoke cases and all four language and layout integration cases passed. The browser suites made no live model calls or submission runs. Project dependencies and the virtual environment were unchanged.

### Earlier checks

- Follow-up browser-to-API integration suite passed all four Python/JavaScript × Workspace A/B scenarios (desktop 1440 × 900, mobile 320 × 720). Browser requests reached the real FastAPI routes, schemas, OpenRouter adapter and repair controller; only provider HTTP and Docker runner boundaries were simulated. Verified rejected invalid input, generation error/recovery, successful repair, no model call on initial pass, repeated-code stop, three-run/two-repair limit, timeout, provider/sandbox errors, exact unchanged tests and restore. Private configuration was not loaded; submitted source was compared as text only and never executed.
- Workspace now has safe, dependency-free lexical highlighting for Python/JavaScript (generated source and both native editors), distinct localized pending/passed/failed/timeout/request-error states, per-run reports and malformed-response handling before any repair editor changes. Narrow layouts keep code scrolling inside its panel.
- 138 offline pytest checks passed. Playwright passed both Workspace variants at 1440 × 900 and 320 × 720 with API routes intercepted: inert source/output, syntax highlighting, transfer, editor scroll, locked pending controls, all test/repair outcomes, invalid responses, error recovery, unchanged tests and restore. No API contract or dependency manifest changed; no submitted or generated solution was executed.
- Chromium was supplied temporarily for the checks (the system launcher lacked a binary and the Playwright CDN returned 403). Docker was unavailable during those earlier offline checks and live provider credentials were not accessed.

- Self-Repair merged into main via [PR #5](https://github.com/dsasadsz/diplom_Ai_CodeVerifier/pull/5) (`29a89c1`).

- [Repair API](backend/app/api/repair.py) and [controller](backend/app/services/repair.py) use the original tests, stop at the first pass and enforce at most three runs and two model calls. Only recognized diagnostics are included in the model feedback.
- Real Docker with simulated OpenAI and Ollama HTTP responses passed all four provider/language combinations after one repair each. An initial pass, a Docker timeout and a zero repair budget each stopped after one run and no model calls.
- Live OpenRouter `nvidia/nemotron-3.5-lightning:free` with Docker repaired Python and JavaScript addition functions. Each failed once and passed after one repair. No submission containers remained.
- Playwright verified the initial-pass path, live Python repair, both run reports, locked and unchanged tests, and restoration of the original solution.

- [Test API](backend/app/api/testing.py) and [Docker adapter](backend/app/sandbox/adapter.py) run editable Python and JavaScript tests. Both runners produced expected pass and failure results. [Live checks](docs/sandbox-policy.md#submission-runs) include timeout and output limits.
- Playwright verified the Workspace examples, stale result clearing, a failing assertion, and a live generated Python function transferred into pytest.

- PB-3 [Workspace A and B](README.md#workspace-preview) share the same generation endpoint and [Russian locale](frontend/src/locales/ru.json).
- Earlier Playwright checks used a fake provider for responsive layouts, validation, keyboard submission, timeout messaging, cancellation, help, switching views and inert output.

- Docker accepted the [sandbox configuration](docs/sandbox-policy.md). Three later fixed diagnostics verified normal exits and deadline cleanup. No new diagnostic containers remained.

- Switched from Super VL after NVIDIA returned 404. Lightning returned HTTP 200 on all five live `/generate` tasks. Manual source review matched each request. Generated code was never executed.
- Python tasks included integer addition (10.9 s), lowercase word counts (9.0 s) and sorted distinct integers (8.3 s).
- JavaScript tasks included a case-insensitive ASCII palindrome check ignoring punctuation and spaces (25.1 s) and Celsius conversion (15.9 s).

- Implemented `POST /generate` for Python and JavaScript. The endpoint returns source text without executing it.
- 137 offline tests passed, including 31 [repair checks](tests/test_repair.py), 18 [test endpoint checks](tests/test_testing.py), 8 [Workspace checks](tests/test_workspace.py), 26 generation tests and 54 Docker policy, lifecycle and recovery tests.
- Live recovery removed created and exited diagnostics, refused a running one and safely handled repeat attempts. Both fixtures were removed.
- Playwright confirmed 422 for a blank task and 502 for unavailable Ollama in Swagger UI. Corrected and verified the documented 422, 502, 503 and 504 response shapes.

- Initial inventory on 2026-12-31. Only [AGENTS.md](AGENTS.md) and the [architecture prompt](PROMPT_create_architecture.md) were supplied. The confirmed GitHub repository was empty.
- Pushed the initial README and ignore rules to main in `9737a02`.
- Documented the [workflow](AGENTS.md#when-to-read-and-update-docs) and [planned architecture](ARCHITECTURE.md#task-map) in `100174e`. Russian UI text belongs in locale files. Kazakh and English will follow. Documentation is in English.
- Linked the [README](README.md) and moved detailed baseline observations to the [archive](docs/status-archive.md).
- GitHub and Context7 responded. Playwright verified keyboard navigation on a temporary local directory listing.

## Next

- Await owner approval before merging PR #6. Direct OpenAI and Ollama repair checks remain pending.
- PB-2 still needs runtime evidence for the remaining controls.
- Direct OpenAI and Ollama each still need five live tasks for the original PB-1 criteria. OpenRouter was tested separately.

## Blockers

- Direct OpenAI access remains unverified.
- Local development only. Automatic recovery after a host crash and authentication remain pending.
- Ollama was not detected on the Windows host. No process or response at `127.0.0.1:11434`. Local provider checks remain pending.
