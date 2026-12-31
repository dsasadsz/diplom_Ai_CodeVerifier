# Context economy
- Search with grep first, then read only the needed line range (offset/limit).
- Do not read large files or logs in full.
- Trim command output: head, tail, filter for relevant lines.
- Do not re-read what was already read in this session, unless it has changed.

## How to use this file

Start with [STATUS.md](STATUS.md). Find your task below and open only the files it lists. If the code disagrees with this map, trust the code and fix the map.

`done` requires evidence, `partial` means some deliverables exist, and `planned` means no implementation is present here. Every path, symbol and test in a planned row is a proposal. The file tree lists existing files.

## Task map

`app/` means `backend/app/`, `ui/` means `frontend/src/` and `tests/` means repository-level tests.

| Task | Files to edit | Key symbols | Related tests | Status |
| --- | --- | --- | --- | --- |
| Session workflow | [AGENTS.md](AGENTS.md), [STATUS.md](STATUS.md), [archive](docs/status-archive.md) | When to read and update docs | Check required sections | done |
| Architecture and task mapping | [ARCHITECTURE.md](ARCHITECTURE.md), [prompt](PROMPT_create_architecture.md) | Task map | Verify links and file inventory | done |
| Setup and run instructions | [README.md](README.md), [.gitignore](.gitignore), `requirements.txt` | Local configuration | pip check, server smoke test | partial |
| PB-1 generation | `app/api/generate.py`, `app/services/generation.py` | `generate`, `extract_code` | `tests/test_generate.py` | partial |
| Provider interface and selection | `app/llm/provider.py`, `app/llm/factory.py` | `LLMProvider`, `get_provider` | `tests/test_providers.py` | partial |
| OpenAI, OpenRouter and Ollama | `app/llm/openai.py`, `app/llm/ollama.py` | `OpenAIProvider`, `OpenRouterProvider`, `OllamaProvider` | `tests/test_providers.py` | partial |
| Generation prompt | `app/llm/prompts.py` | `generation_prompt` | `tests/test_generate.py` | done |
| Generation API and schemas | `app/main.py`, `app/api/schemas.py`, `app/api/generate.py` | `app`, `GenerateRequest`, `GenerateResponse`, `ErrorResponse` | `tests/test_generate.py` | done |
| Configuration | `app/config.py`, `.env.example` | `Settings`, `get_settings` | `tests/test_providers.py` | done |
| PB-2 sandbox policy | `app/sandbox/policy.py`, [configuration evidence](docs/sandbox-policy.md) | `SandboxPolicy`, `docker_options` | `tests/sandbox/test_policy.py` | partial |
| Fixed Docker lifecycle checks | `app/sandbox/lifecycle.py` | `check`, `DeadlineExceeded`, `_cleanup` | `tests/sandbox/test_lifecycle.py` | done |
| Manual diagnostic recovery | `app/sandbox/recovery.py`, `app/sandbox/lifecycle.py` | `recover`, `CHECK_LABEL`, `NAME_PREFIX` | `tests/sandbox/test_recovery.py` | done |
| Sandbox execution | `app/sandbox/adapter.py`, `sandbox/run.sh`, `sandbox/python/Dockerfile`, `sandbox/javascript/Dockerfile` | `run_tests`, `_archive`, `_attach` | `tests/test_testing.py`, live Docker cases | done |
| PB-3 HTML Workspace A and B | `frontend/index.html`, `ui/workspace.js`, `ui/workspace.css`, `backend/workspace.py` | `setLayout`, `form.onsubmit`, `status` | `tests/test_workspace.py`, Playwright | done |
| React migration | `ui/pages/Workspace.tsx`, `ui/workspace/VariantA.tsx`, `ui/workspace/VariantB.tsx` | `Workspace`, `VariantA`, `VariantB` | `tests/ui/workspace.spec.ts` | planned |
| Test API | `app/main.py`, `app/api/testing.py`, `app/api/schemas.py` | `test_code`, `RunRequest`, `RunResult` | `tests/test_testing.py` | done |
| Editable tests and results | `frontend/index.html`, `ui/workspace.js`, `ui/workspace.css`, `ui/locales/ru.json` | `checkForm.onsubmit`, `clearReport` | `tests/test_workspace.py`, Playwright | done |
| Self-Repair | `app/api/repair.py`, `app/api/schemas.py`, `app/services/repair.py`, `app/llm/prompts.py` | `repair`, `run_with_repair`, `failure_summary`, `repair_prompt` | `tests/test_repair.py`, live Docker and OpenRouter | done |
| Workspace repair action | `frontend/index.html`, `ui/workspace.js`, `ui/workspace.css`, `ui/locales/ru.json` | `showRepair`, `checkForm.onsubmit` | `tests/test_workspace.py`, Playwright | done |
| Login and guest access | `ui/pages/Login.tsx` | `Login` | `tests/ui/login.spec.ts` | planned |
| Workspace highlighting, statuses, errors and mobile layout | `frontend/index.html`, `ui/highlight.js`, `ui/workspace.js`, `ui/workspace.css`, `ui/locales/ru.json` | `highlight`, `editorHighlight`, `showOutcome`, `validRun`, `validRepair`, `runReport` | `tests/test_workspace.py`, `tests/browser/workspace_smoke.py`, `tests/browser/workspace_integration.py` | partial (offline browser and API integration verified; live regression pending) |
| React/Monaco editor migration | `ui/workspace/Editor.tsx`, `ui/styles/workspace.css` | `Editor` | `tests/ui/mobile.spec.ts` | planned |
| Analysis and results | `ui/pages/Analysis.tsx` | `Analysis` | `tests/ui/analysis.spec.ts` | planned |
| Profile and history | `ui/pages/Profile.tsx` | `Profile` | `tests/ui/profile.spec.ts` | planned |
| Russian Workspace text | `ui/locales/ru.json` | Locale keys | `tests/test_workspace.py` | done |
| Kazakh and English translations | `ui/locales/kk.json` and `ui/locales/en.json` | Locale keys | `tests/ui/locales.spec.ts` | planned |
| PostgreSQL and history | `app/repositories/tasks.py`, `app/repositories/results.py` | `TaskRepository`, `ResultRepository` | `tests/test_history.py` | planned |
| Authentication and permissions | `app/api/auth.py`, `app/services/auth.py` | `current_user` | `tests/test_auth.py` | planned |
| Metrics on 20–40 fixed tasks | `evaluation/tasks.json`, `evaluation/metrics.py` | Pass@1, Pass@3, duration, repair success | `tests/test_metrics.py` | planned |
| Teacher module | `ui/pages/Teacher.tsx`, `app/api/teacher.py` | `Teacher` | `tests/ui/teacher.spec.ts` | planned |
| Java, C++ and C# | `app/services/languages.py`, `sandbox/` | Language registry | `tests/test_languages.py` | planned |
| Static analysis and security metrics | `app/services/analysis.py`, `evaluation/metrics.py` | Bandit, Semgrep, ESLint, security pass rate | `tests/test_analysis.py` | planned |

## File tree

- [backend/app/api/repair.py](backend/app/api/repair.py) exposes the repair endpoint and maps provider errors.
- [backend/app/services/repair.py](backend/app/services/repair.py) filters failure data, preserves the original tests and enforces retry limits.
- [tests/test_repair.py](tests/test_repair.py) verifies loop behavior and provider requests with offline doubles.

- [backend/app/api/testing.py](backend/app/api/testing.py) limits concurrent requests and maps runtime errors.
- [backend/app/sandbox/adapter.py](backend/app/sandbox/adapter.py) packages two files, runs the selected image, bounds output and performs cleanup.
- [sandbox/run.sh](sandbox/run.sh) unpacks the API-created archive inside the temporary filesystem and starts the runner.
- [sandbox/python/Dockerfile](sandbox/python/Dockerfile) builds the pytest image.
- [sandbox/javascript/Dockerfile](sandbox/javascript/Dockerfile) builds the Jest image.
- [tests/test_testing.py](tests/test_testing.py) checks request handling, archive contents and lifecycle outcomes with simulated Docker.

- [backend/workspace.py](backend/workspace.py) mounts the optional static preview alongside the original API.
- [frontend/index.html](frontend/index.html) defines the shared accessible form, result panel and help dialog.
- [frontend/src/workspace.js](frontend/src/workspace.js) handles layout, generation, response validation, testing, repair reports and restoration.
- [frontend/src/highlight.js](frontend/src/highlight.js) renders basic lexical highlighting with inert text nodes and synchronizes native textarea mirrors.
- [frontend/src/workspace.css](frontend/src/workspace.css) styles both responsive layouts.
- [frontend/src/tiles.svg](frontend/src/tiles.svg) illustrates the focus view.
- [frontend/src/locales/ru.json](frontend/src/locales/ru.json) contains Russian interface strings and examples.
- [tests/test_workspace.py](tests/test_workspace.py) checks assets, localization and same-origin generation with a fake provider.
- [tests/browser/workspace_smoke.py](tests/browser/workspace_smoke.py) checks the two Workspace layouts at desktop and narrow mobile widths with every API action intercepted.
- [tests/browser/workspace_integration.py](tests/browser/workspace_integration.py) exercises the actual Workspace API, provider adapter and repair controller from a browser with scripted HTTP and Docker runner boundaries, without loading private configuration or executing submitted code.

- [backend/app/sandbox/policy.py](backend/app/sandbox/policy.py) defines bounded resource settings and fixed Docker options.
- [backend/app/sandbox/lifecycle.py](backend/app/sandbox/lifecycle.py) runs only fixed diagnostics with a shared start/wait deadline and scoped cleanup.
- [tests/sandbox/test_lifecycle.py](tests/sandbox/test_lifecycle.py) simulates Docker responses, deadlines, interruptions and removal failures.
- [backend/app/sandbox/recovery.py](backend/app/sandbox/recovery.py) removes one identified stopped diagnostic on explicit request.
- [tests/sandbox/test_recovery.py](tests/sandbox/test_recovery.py) covers identity, state, repeated cleanup and removal errors.
- [tests/sandbox/test_policy.py](tests/sandbox/test_policy.py) checks the policy without invoking Docker.
- [docs/sandbox-policy.md](docs/sandbox-policy.md) records configuration evidence and remaining runtime requirements.

- [.gitignore](.gitignore) excludes local credentials, environments and build output.
- [README.md](README.md) introduces the project and records run readiness.
- [AGENTS.md](AGENTS.md) defines working rules, security constraints and backlog acceptance criteria.
- [PROMPT_create_architecture.md](PROMPT_create_architecture.md) specifies how to maintain this map.
- [ARCHITECTURE.md](ARCHITECTURE.md) maps work to existing and proposed files.
- [STATUS.md](STATUS.md) records current evidence, active files, next steps and blockers.
- [docs/status-archive.md](docs/status-archive.md) preserves earlier audit details for historical reference.
- [requirements.txt](requirements.txt) pins direct runtime and test dependencies.
- [.env.example](.env.example) lists configuration defaults with a blank key.
- [backend/app/main.py](backend/app/main.py) registers the router and safe error responses.
- [backend/app/config.py](backend/app/config.py) loads and validates local settings.
- [backend/app/api/schemas.py](backend/app/api/schemas.py) defines input and output models.
- [backend/app/api/generate.py](backend/app/api/generate.py) handles generation requests.
- [backend/app/services/generation.py](backend/app/services/generation.py) coordinates generation and extracts source.
- [backend/app/llm/prompts.py](backend/app/llm/prompts.py) separates instructions from task text.
- [backend/app/llm/provider.py](backend/app/llm/provider.py) enforces timeouts and translates upstream failures.
- [backend/app/llm/factory.py](backend/app/llm/factory.py) selects the configured adapter.
- [backend/app/llm/openai.py](backend/app/llm/openai.py) handles OpenAI and OpenRouter Chat Completions.
- [backend/app/llm/ollama.py](backend/app/llm/ollama.py) handles non-streaming Ollama chat.
- [tests/test_generate.py](tests/test_generate.py) checks the API with a fake generator.
- [tests/test_providers.py](tests/test_providers.py) checks configuration and simulated provider HTTP responses.

## Request flow

The optional [Workspace preview](README.md#workspace-preview) serves `/workspace/?variant=a` or `?variant=b`. Both post the task and language to `/generate`. The browser creates text nodes and fixed-class lexical highlight spans for source, labels it untested and keeps native textareas as the editable source of truth. Run output is assigned only to `textContent`. Malformed success responses are rejected before solution changes. No code is evaluated or saved by the UI.

Generation, testing and repair are explicit actions. Only the user edits the tests.

- `POST /generate` — `generate` validates the task and language. `get_provider` selects the configured provider. `generation_prompt` and `extract_code` prepare the request and return code without executing it.
- `POST /test` — `RunRequest` validates language, code and tests. `test_code` acquires a slot. `run_tests` selects a local image and streams a fixed two-file archive into a fresh container. `RunResult` reports status, output and elapsed milliseconds after cleanup.
- `POST /repair` — `run_with_repair` calls `run_in_slot` for each candidate. Only a failed run with remaining budget triggers `get_provider` and `repair_prompt`. `failure_summary` selects up to 12 recognized diagnostic signals within 512 characters. Every candidate uses the original tests. Stop on success, timeout, duplicate code, budget exhaustion or infrastructure failure.

The [repair contract](README.md#self-repair) returns the last tested code and per-run reports. Keep practice tests separate from fixed evaluation tasks.

## LLM providers

Generation and repair share `LLMProvider.generate` with separate prompts. OpenRouter defaults to `nvidia/nemotron-3.5-lightning:free`. See [live checks](STATUS.md#done). Settings are cached until restart.

| Selection in local `.env` | Settings |
| --- | --- |
| `LLM_PROVIDER=openai` and `OPENAI_BACKEND=openai` | `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `LLM_PROVIDER=openai` and `OPENAI_BACKEND=openrouter` | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`. Response provider remains `openai`. |
| `LLM_PROVIDER=ollama` | `OLLAMA_BASE_URL` (default `http://localhost:11434`), `OLLAMA_MODEL` |
| All | `LLM_TIMEOUT_S`, `REPAIR_MAX_RUNS` (1–3), `REPAIR_MAX_REPAIRS` (0–2) |

## Commands

Use the [Windows setup](README.md#local-setup). From the root with the virtual environment active, run `python -m pip install -r requirements.txt`, `python -m uvicorn backend.app.main:app` and `python -m pytest -q`. Tests use fakes. With Playwright and Chromium available, run `python tests/browser/workspace_smoke.py` for the offline browser regression suite and `python tests/browser/workspace_integration.py` for the browser-to-API integration suite. Direct OpenAI and Ollama checks are pending.

## Sandbox rules

The [mandatory security rules](AGENTS.md#5-security-mandatory) apply to generated and user code, including tests. No execution on the host or in the API process. If isolation is unavailable, stop execution.

- Require `--network none`, non-root `--user`, `--read-only`, `--cap-drop ALL` and `--security-opt no-new-privileges`.
- Bound memory, CPUs, processes and execution time. Use a size-limited `--tmpfs /tmp` only when needed.
- Never mount the Docker socket. Keep secrets out of prompts, logs and version control.
