# Project status

## In progress

- No active edits. Test execution is available for local development.

## Done

- [Test API](backend/app/api/testing.py) and [Docker adapter](backend/app/sandbox/adapter.py) run editable Python and JavaScript tests. Both runners produced expected pass and failure results. [Live checks](docs/sandbox-policy.md#submission-runs) include timeout and output limits.
- Playwright verified the Workspace examples, stale result clearing, a failing assertion, and a live generated Python function transferred into pytest.

- PB-3 [Workspace A and B](README.md#workspace-preview) share the same generation endpoint and [Russian locale](frontend/src/locales/ru.json).
- Earlier Playwright checks used a fake provider for responsive layouts, validation, keyboard submission, timeout messaging, cancellation, help, switching views and inert output.

- Docker accepted the [sandbox configuration](docs/sandbox-policy.md). Three later fixed diagnostics verified normal exits and deadline cleanup. No new diagnostic containers remained.

- Switched from Super VL after NVIDIA returned 404. Lightning returned HTTP 200 on all five live `/generate` tasks. Manual source review matched each request. Generated code was never executed.
- Python tasks included integer addition (10.9 s), lowercase word counts (9.0 s) and sorted distinct integers (8.3 s).
- JavaScript tasks included a case-insensitive ASCII palindrome check ignoring punctuation and spaces (25.1 s) and Celsius conversion (15.9 s).

- Implemented `POST /generate` for Python and JavaScript. The endpoint returns source text without executing it.
- 106 offline tests passed, including 18 [test endpoint checks](tests/test_testing.py), 8 [Workspace checks](tests/test_workspace.py), 26 generation tests and 54 Docker policy, lifecycle and recovery tests.
- Live recovery removed created and exited diagnostics, refused a running one and safely handled repeat attempts. Both fixtures were removed.
- Playwright confirmed 422 for a blank task and 502 for unavailable Ollama in Swagger UI. Corrected and verified the documented 422, 502, 503 and 504 response shapes.

- Initial inventory on 2026-12-31. Only [AGENTS.md](AGENTS.md) and the [architecture prompt](PROMPT_create_architecture.md) were supplied. The confirmed GitHub repository was empty.
- Pushed the initial README and ignore rules to main in `9737a02`.
- Documented the [workflow](AGENTS.md#when-to-read-and-update-docs) and [planned architecture](ARCHITECTURE.md#task-map) in `100174e`. Russian UI text belongs in locale files. Kazakh and English will follow. Documentation is in English.
- Linked the [README](README.md) and moved detailed baseline observations to the [archive](docs/status-archive.md).
- GitHub and Context7 responded. Playwright verified keyboard navigation on a temporary local directory listing.

## Next

- Next functional task is repair using test feedback. Confirm the API contract first. Defer visual polish.
- PB-2 still needs runtime evidence for the remaining controls.
- Direct OpenAI and Ollama each still need five live tasks for the original PB-1 criteria. OpenRouter was tested separately.

## Blockers

- Direct OpenAI access remains unverified.
- Local development only. Automatic recovery after a host crash and authentication remain pending.
- Ollama was not detected on the Windows host. No process or response at `127.0.0.1:11434`. Local provider checks remain pending.
