# Context economy
- Search with grep first, then read only the needed line range (offset/limit).
- Do not read large files or logs in full.
- Trim command output: head, tail, filter for relevant lines.
- Do not re-read what was already read in this session, unless it has changed.

## How to use this file

Start with [STATUS.md](STATUS.md). Find your task below and open only the files it lists. If the code disagrees with this map, trust the code and fix the map.

`done` requires evidence, `partial` means some deliverables exist, and `planned` means no implementation is present here. Every path, symbol and test in a planned row is a proposal. Only the file tree lists existing files. No application directories exist yet.

## Task map

For planned work, `app/` means `backend/app/`, `ui/` means `frontend/src/` and `tests/` means repository-level tests. Grouped file names share their preceding directory.

| Task | Files to edit | Key symbols | Related tests | Status |
| --- | --- | --- | --- | --- |
| Session workflow | [AGENTS.md](AGENTS.md), [STATUS.md](STATUS.md), [archive](docs/status-archive.md) | When to read and update docs | Check required sections | done |
| Architecture and task mapping | [ARCHITECTURE.md](ARCHITECTURE.md), [prompt](PROMPT_create_architecture.md) | Task map | Verify links and file inventory | done |
| Setup and run instructions | [README.md](README.md), [.gitignore](.gitignore) | Local configuration | Ignore checks, run commands pending | partial |
| PB-1 generation | `app/api/generate.py`, `app/services/generation.py` | `generate`, `extract_code` | `tests/test_generate.py` | planned |
| Provider interface and selection | `app/llm/provider.py`, `app/llm/factory.py` | `LLMProvider`, `get_provider` | `tests/test_provider.py` | planned |
| OpenAI and Ollama | `app/llm/openai.py`, `app/llm/ollama.py` | `OpenAIProvider`, `OllamaProvider` | `tests/test_providers.py` | planned |
| Prompts | `app/llm/prompts.py` | `generation_prompt`, `repair_prompt` | `tests/test_prompts.py` | planned |
| API entry point and schemas | `app/main.py`, `app/api/schemas.py` | `app`, `GenerateRequest`, `TestRequest`, `RepairRequest` | `tests/test_schemas.py` | planned |
| Configuration | `app/config.py`, `.env.example` | `Settings` | `tests/test_config.py` | planned |
| PB-2 sandbox isolation | `app/sandbox/adapter.py`, `sandbox/python/Dockerfile`, `sandbox/javascript/Dockerfile` | `SandboxAdapter` | `tests/sandbox/test_isolation.py` | planned |
| PB-3 Workspace A and B | `ui/pages/Workspace.tsx`, `ui/workspace/VariantA.tsx`, `ui/workspace/VariantB.tsx` | `Workspace`, `VariantA`, `VariantB` | `tests/ui/workspace.spec.ts` | planned |
| PB-4 five-person study | `docs/research/workspace-study.md` | Protocol and observations | Team study records | planned |
| Test execution | `app/api/test.py`, `app/services/testing.py` | `test_code`, `run_tests` | `tests/test_testing.py` | planned |
| Self-Repair | `app/api/repair.py`, `app/services/repair.py` | `repair`, `run_with_repair` | `tests/test_repair.py` | planned |
| Login and guest access | `ui/pages/Login.tsx` | `Login` | `tests/ui/login.spec.ts` | planned |
| Editor and mobile layout | `ui/workspace/Editor.tsx`, `ui/styles/workspace.css` | `Editor` | `tests/ui/mobile.spec.ts` | planned |
| Analysis and results | `ui/pages/Analysis.tsx` | `Analysis` | `tests/ui/analysis.spec.ts` | planned |
| Profile and history | `ui/pages/Profile.tsx` | `Profile` | `tests/ui/profile.spec.ts` | planned |
| All UI text | `ui/locales/ru.json`, later `ui/locales/kk.json` and `ui/locales/en.json` | Locale keys | `tests/ui/locales.spec.ts` | planned |
| PostgreSQL and history | `app/repositories/tasks.py`, `app/repositories/results.py` | `TaskRepository`, `ResultRepository` | `tests/test_history.py` | planned |
| Authentication and permissions | `app/api/auth.py`, `app/services/auth.py` | `current_user` | `tests/test_auth.py` | planned |
| Metrics on 20–40 fixed tasks | `evaluation/tasks.json`, `evaluation/metrics.py` | Pass@1, Pass@3, duration, repair success | `tests/test_metrics.py` | planned |
| Teacher module | `ui/pages/Teacher.tsx`, `app/api/teacher.py` | `Teacher` | `tests/ui/teacher.spec.ts` | planned |
| Java, C++ and C# | `app/services/languages.py`, `sandbox/` | Language registry | `tests/test_languages.py` | planned |
| Static analysis and security metrics | `app/services/analysis.py`, `evaluation/metrics.py` | Bandit, Semgrep, ESLint, security pass rate | `tests/test_analysis.py` | planned |

## File tree

- [.gitignore](.gitignore) excludes local credentials, environments and build output.
- [README.md](README.md) introduces the project and records run readiness.
- [AGENTS.md](AGENTS.md) defines working rules, security constraints and backlog acceptance criteria.
- [PROMPT_create_architecture.md](PROMPT_create_architecture.md) specifies how to maintain this map.
- [ARCHITECTURE.md](ARCHITECTURE.md) maps work to existing and proposed files.
- [STATUS.md](STATUS.md) records current evidence, active files, next steps and blockers.
- [docs/status-archive.md](docs/status-archive.md) preserves earlier audit details for historical reference.

## Request flow

All three routes are planned. Confirm schemas and who supplies tests before implementation. Keep provider logic separate from orchestration and give one controller ownership of the retry budget.

- `POST /generate` — `generate` validates the task and language. `get_provider` selects the configured provider. `generation_prompt` and `extract_code` prepare the request and return code without executing it.
- `POST /test` — `test_code` validates the request. `run_tests` selects pytest or Jest. Only `SandboxAdapter` may execute the submitted code and tests in an isolated container.
- `POST /repair` — `repair` prepares a short, redacted failure summary for the provider. `run_with_repair` coordinates the proposed full loop with up to three test runs and two repairs. Return the final code, test results and `passed` or `failed`.

Keep editable practice tests separate from the fixed evaluation set. The entry point for the full loop still needs approval.

## LLM providers

Both providers are required. The planned `LLMProvider` interface exposes `generate` and `repair`. Keep provider-specific requests and error handling in `backend/app/llm/`. Distinguish timeouts, empty responses and provider errors.

| Selection in local `.env` | Planned settings |
| --- | --- |
| `LLM_PROVIDER=openai` | `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `LLM_PROVIDER=ollama` | `OLLAMA_BASE_URL` (default `http://localhost:11434`), `OLLAMA_MODEL` |
| Both | `LLM_TIMEOUT_S` |

## Commands

No install, run or application test commands exist for either provider. Add verified commands to [README.md](README.md) with PB-1. Do not open `.env`.

| Provider | Install | Run | Test |
| --- | --- | --- | --- |
| OpenAI | planned | planned | Offline fake plus five or more manual tasks planned |
| Ollama | planned | planned | Offline fake plus five or more manual tasks planned |

## Sandbox rules

The [mandatory security rules](AGENTS.md#5-security-mandatory) apply to generated and user code, including tests. No execution on the host or in the API process. If isolation is unavailable, stop execution.

- Require `--network none`, non-root `--user`, `--read-only`, `--cap-drop ALL` and `--security-opt no-new-privileges`.
- Bound memory, CPUs, processes and execution time. Use a size-limited `--tmpfs /tmp` only when needed.
- Never mount the Docker socket. Keep secrets out of prompts, logs and version control.
