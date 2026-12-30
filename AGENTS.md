# Context economy
- Search with grep first, then read only the needed line range (offset/limit).
- Do not read large files or logs in full.
- Trim command output: head, tail, filter for relevant lines.
- Do not re-read what was already read in this session, unless it has changed.

# AI-CodeVerifier
Read ARCHITECTURE.md before exploring. Update it in the same change when files are added, moved or removed.

## When to read and update docs

- Session start: read STATUS.md.
- Before looking for code: read the task map in ARCHITECTURE.md.
- Before editing: list the files under "In progress" in STATUS.md.
- After a task: update STATUS.md; update ARCHITECTURE.md if structure changed.
- Read the archive only when history is needed.

## 1. Product
Student Capstone web platform: the user describes a task in plain language, picks Python or JavaScript, an LLM writes code, unit tests run in an isolated Docker container. On failure the traceback goes back to the LLM (Self-Repair).
Flow: task → generate → sandbox test → analyze traceback → repair → result.
Users: CS students, IT teachers, junior developers. Value: no manual copying, test writing and traceback reading. Versus Snyk, GitHub Code Security, SonarQube, OpenHands: a simple learning flow in one window.

## 2. Current state
- The original brief described a demo with Login (including guest access), Workspace, Analysis and Profile. Its check reportedly compared code with a template.
- The owner confirmed that the prototype is unavailable. Build from scratch. See [STATUS.md](STATUS.md) for verified progress.
- Keep documentation in English. Use Russian first for the UI and keep all visible text in locale files for future Kazakh and English translations.

## 3. Stack
- Frontend: React + Monaco.
- Backend: Python, FastAPI, Pydantic.
- LLM: OpenAI API AND local Ollama (e.g. Qwen2.5-Coder). Both must work; switch with `LLM_PROVIDER=openai|ollama`, no code changes.
- Sandbox: Docker + pytest / Jest.
- DB: PostgreSQL (not required for first demo).

## 4. Backend modules
- API Router / Auth: validation, permissions.
- LLM Client: one interface, two providers.
- Generation Service: prompt, code extraction.
- Test Orchestrator: choose or create tests, run.
- Sandbox Adapter: container, stdout/stderr, limits.
- Repair Controller: shorten traceback, retry, cycle limit.
- Repository Layer: tasks, code versions, test results.

Endpoints: `POST /generate`, `/test`, `/repair`.
Loop: generate, then up to 3 test runs with up to 2 repairs between them; return `passed` or `failed` with code and test results.

## 5. Security (mandatory)
LLM and user code is untrusted. Never execute it in the API process or on the host.
- `--network none`, non-root `--user`, `--read-only`.
- Limits: `--memory`, `--cpus`, `--pids-limit`, execution timeout.
- `--cap-drop ALL`, `--security-opt no-new-privileges`, size-limited `--tmpfs /tmp` if tests need it.
- No Docker socket in the container.
- No secrets in prompts, logs or repo.

## 6. Plan (in order)
### Sprint 1 (10 working days)
1. PB-1 `/generate` (top priority). Done when: returns Python and JS; OpenAI ↔ Ollama switches by config; error, timeout and empty answer give clear messages; at least 5 tasks checked manually on each provider.
2. PB-2: 7 sandbox tests (network, non-root, filesystem write, infinite loop, memory overflow, many processes, `/var/run/docker.sock`). Done when: results recorded, vulnerabilities ranked, recommendations for Sandbox Adapter written.
3. PB-3: two Workspace variants. A: crowded, all panels on one screen. B: minimal (task field, language, one main button, result; max 4 steps). Figma is done by a human; agent may make HTML versions.

### Full MVP
Prioritize working features. Keep the existing Workspace layouts and defer visual polish. No usability study is required.

1. `/test`: pytest and Jest in sandbox.
2. `/repair` and Self-Repair.
3. UI: Passed/Failed, clear errors, syntax highlighting, mobile layout.
4. PostgreSQL, history, auth.
5. Metrics on 20–40 tasks: Pass@1, Pass@3, test time, Self-Repair success rate.

### Later
Teacher module, Java/C++/C#, Bandit/Semgrep/ESLint security, security pass rate.

## 7. Targets (goals, not results)
Task success ≥80%, UI rating ≥4/5, main action under 2 min, Self-Repair success ≥80%. Never invent results.

## 8. Open questions (defaults are proposals, not from source documents)
- Who writes tests? LLM proposes, user sees and edits. Metrics need a fixed test set.
- "Up to 3 iterations" = 3 runs, 2 repairs; configurable.
- Limits: 10 s, 256 MB, 1 CPU, 64 processes; configurable.
- Deadline differs (4, 6 or 8 weeks): follow the plan order.

## 9. Working rules
- Check current progress and propose a short plan before starting the next functional task.
- One task at a time; make the smallest change that solves it.
- Ask before adding dependencies, deleting files or changing the API contract.
- API keys only in `.env` (never read or print it); keep `.env.example` updated.
- Automated tests use a fake LLM: no network, no API cost.
- After each task run tests and update README run commands.
- Report what was verified and what was not. Do not call a feature done if it works only on demo data.
