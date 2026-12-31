# AI-CodeVerifier

AI-CodeVerifier is a student capstone project. The goal is to turn a task description into Python or JavaScript, run tests in an isolated container, and use failures to guide repairs.

Use the Russian Workspace to generate Python or JavaScript, edit a solution and its tests, and run them in Docker. Testing works without an LLM. Self-Repair requests a new solution only if the tests fail.

## Local setup

Use Python 3.11 or newer (tested on Windows with Python 3.12). Run in PowerShell from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

The tests use fake responses and need no credentials, Docker or model server. For live generation, configure one provider in your private root `.env` and restart the API after changing settings.

| Provider | Configuration | Prerequisite |
| --- | --- | --- |
| OpenRouter (example configuration) | `LLM_PROVIDER=openai`, `OPENAI_BACKEND=openrouter`, `OPENROUTER_MODEL=nvidia/nemotron-3.5-lightning:free` | Set `OPENROUTER_API_KEY` locally. Keep confidential and personal data out of tasks. |
| Ollama (fallback without configuration) | `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=qwen2.5-coder` | A running local server with the chosen model available |
| OpenAI | `LLM_PROVIDER=openai`, `OPENAI_BACKEND=openai`, `OPENAI_MODEL=gpt-4o-mini`, `OPENAI_API_KEY` | A key with access to the selected model. Requests transmit the task to OpenAI and can incur charges. |

The API field `provider` identifies the adapter. OpenRouter uses the `openai` adapter with a separate URL and key. The example sets a 120-second timeout.

Set `LLM_TIMEOUT_S` to a positive number of seconds (default 60). Never commit `.env` or put secrets in tasks. Start the API with either configuration.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

## Workspace preview

Use this command instead of the API-only command above to serve both HTML prototypes and the existing API on the same local port. No frontend build is required.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.workspace:app --host 127.0.0.1 --port 8000
```

| Open in a browser | Layout |
| --- | --- |
| `http://127.0.0.1:8000/workspace/?variant=a` | Task, examples, result and request details in separate panels |
| `http://127.0.0.1:8000/workspace/?variant=b` | Focused task form and result (default) |

Enter a task or select an example, choose Python or JavaScript, then generate with the main button or Ctrl+Enter (Command+Enter on macOS). Examples replace the current input. Switching views preserves the task and result in memory. Reloading clears the result. Stopping the browser wait may leave a provider request running.

Generation uses your configured provider; keep sensitive information out of tasks. For now use the OpenRouter free model shown in [Local setup](#local-setup). Generated source is highlighted but explicitly marked untested. The solution and test editors retain native textarea editing and show basic Python and JavaScript lexical highlighting (keywords, strings, numbers and comments). This is not a parser or Monaco; complex syntax may be colored approximately. Long source lines scroll inside the editors rather than widening the page.

### Verify the Workspace

Run the regular offline tests from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q tests/test_workspace.py
```

With Python Playwright and its Chromium browser already available in the verification environment, run the separate browser smoke suite:

```powershell
.\.venv\Scripts\python.exe tests/browser/workspace_smoke.py
```

No additional runtime dependencies are required by the Workspace. The suite starts a temporary loopback server, intercepts all three API actions and checks both variants at 1440 × 900 and 320 × 720. It covers highlighting, literal untrusted output, transfer, editor scrolling, pending controls, Passed/Failed/Timeout, validation, server/network/malformed-response handling, Self-Repair run reports and restoration. It never contacts a model or runs submitted code.

For an additional offline browser-to-API integration check, run:

```powershell
.\.venv\Scripts\python.exe tests/browser/workspace_integration.py
```

With an existing Windows Chrome installation, run both suites from the Python environment containing Playwright and the project dependencies. Adjust the executable path as needed.

```powershell
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
python tests/browser/workspace_smoke.py --browser-executable $chrome
python tests/browser/workspace_integration.py --browser-executable $chrome
```

The integration suite starts the actual Workspace and FastAPI application, sends real browser requests to `/generate`, `/test` and `/repair`, and uses the actual schemas, OpenRouter HTTP adapter, prompt construction and repair loop. Only the provider HTTP transport and Docker runner are replaced by scripted test doubles. Private configuration is not loaded. The four scenarios cover both languages in Workspace A (1440 × 900) and B (320 × 720), including API validation, generation errors and recovery, initial pass, successful repair, repeated code, exhausted repair budget, timeout, provider failure, unavailable sandbox, unchanged tests and restore.

### Live Workspace review checklist

Offline suite success is not evidence of real Docker execution or live provider availability. Before approving the UI milestone, run the [local setup](#local-setup) and [runner image setup](#run-editable-tests), then start the Workspace with the existing free OpenRouter configuration. Do not execute generated or edited source directly on the host.

1. For each language (Python and JavaScript), insert the built-in sample and run its tests. Expect a green Passed result and duration.
2. Change the solution's addition to subtraction without changing the tests. Run the tests again; expect a red Failed result with the runner output.
3. Select **Проверить и исправить** and review the ordered runs. With an available free model, check whether the original failure is repaired within three runs and two model replies; do not treat the provider as guaranteed to repair it. Confirm that the tests remain identical.
4. If generated repair code changed the editor, use **Вернуть исходный код**. Confirm the original solution returns and stale results clear.
5. Generate an addition solution, transfer it to the test editor, and supply matching tests. For JavaScript, request a CommonJS export supported by the runner. Verify syntax highlighting and correct source transfer.
6. Repeat the workflow in both Workspace layouts, including a narrow mobile viewport. Record actual status, duration, run/model count and any errors, without storing credentials or personal data.

After the last run, confirm that no new submission containers remain. Compare with the same command before starting if another session is active.

```powershell
docker ps -a --filter label=ai-codeverifier.submission --format '{{.ID}} {{.Status}}'
```

Keep the live review pending if Docker, the free model or its credentials are unavailable. See the [PR #6 live results](STATUS.md#workspace-live-review). Merge only after owner approval.

## Run editable tests

Start Docker Desktop with Linux containers. Build the dedicated images from the repository root before the first run and after changes under `sandbox/`. The build downloads dependencies. Submissions use local images with networking disabled.

```powershell
docker build -f sandbox/python/Dockerfile -t aicv-python:1 sandbox
docker build -f sandbox/javascript/Dockerfile -t aicv-javascript:1 sandbox
```

In the [Workspace](README.md#workspace-preview), expand **Проверка кода в Docker**, choose a language, select **Вставить пример**, then **Запустить тесты**. Change the expected value and run again to see a failure. To use a generated solution, select **Перенести в тесты** and supply matching tests. The test form has its own language selector.

| Language | Solution | Tests |
| --- | --- | --- |
| Python | `solution.py` | `test_solution.py` imports from `solution` and defines pytest functions named `test_*` |
| JavaScript | `solution.js` exports through `module.exports` | `solution.test.js` uses `require('./solution')` and Jest |

`POST /test` takes `language`, `code` and `tests`. Each source field accepts up to 65,536 characters. Example for PowerShell:

```powershell
$body = @{
    language = 'python'
    code = 'def add(a, b): return a + b'
    tests = "from solution import add`ndef test_sum(): assert add(2, 3) == 5"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/test -ContentType 'application/json; charset=utf-8' -Body $body
```

A completed request returns `status` (`passed`, `failed` or `timeout`), `output` and `duration_ms`. The Workspace presents distinct Russian status labels, duration and a separately labeled run report. Pending requests lock editors; editing afterward clears stale reports. HTTP 422 means invalid fields, 429 means both slots are busy and 503 means infrastructure failure. Request and malformed-response errors are shown separately from test failures. The draft is retained. A one-run repair response must return the submitted source. A later run must report a different candidate. See [runner limits and evidence](docs/sandbox-policy.md#submission-runs).

Keep this development server on loopback. It has no authentication. Use a trusted local Docker context and images built from this repository. A passing result describes the supplied tests only. Do not use the result for trusted grading.

## Self-Repair

Start the [Workspace](README.md#workspace-preview) with both [runner images](README.md#run-editable-tests) available. Expand **Проверка кода в Docker**, insert a sample, then select **Проверить и исправить**. The original sample should pass without a model call. To try a repair, change the addition in the solution to subtraction, leave the tests unchanged and select the same action. Review the final code, the localized overall status, each labeled run report with its duration, and the model call count. **Вернуть исходный код** restores the solution from before the repair.

**Privacy:** When a test fails, the configured provider receives the solution, original tests, optional task and a short failure summary. The summary contains only recognized error types, matchers and source locations. Free-form test output stays out of prompts. Common credential patterns block submission to the provider, but detection is incomplete. Keep secrets and personal information out of all fields.

`POST /repair` accepts the same `language`, `code` and `tests` fields as `/test` plus optional `task` (up to 8,192 characters). This PowerShell example makes a live model request if the first run fails and repairs are enabled.

```powershell
$body = @{
    language = 'python'
    task = 'Return the sum of a and b.'
    code = 'def add(a, b): return a - b'
    tests = "from solution import add`ndef test_sum(): assert add(2, 3) == 5"
} | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/repair -ContentType 'application/json; charset=utf-8' -Body $body
$result | Select-Object status, reason, repairs, code
$result.runs | Select-Object status, duration_ms, output
```

The server returns `passed` or `failed`, the last tested code, ordered `runs` and the number of model replies in `repairs`. Each run uses a fresh container and the original tests. A pass, execution timeout, repeated solution or exhausted budget ends the loop. The `reason` field is `passed`, `timeout`, `unchanged` or `limit`. A repeated answer counts as a model reply and is never run again.

Set `REPAIR_MAX_RUNS` (1–3, default 3) and `REPAIR_MAX_REPAIRS` (0–2, default 2) in the private configuration and restart the server. The first limit reached stops retries. Setting the repair budget to zero runs just the original solution. The client cannot raise either limit.

Provider errors and empty answers return HTTP 502, provider timeouts return 504, unavailable Docker or configuration returns 503, busy slots return 429 and invalid or sensitive input returns 422. These errors stop the operation and leave the Workspace editor unchanged. Docker execution timeouts are reported in `runs`.

Run `.\.venv\Scripts\python.exe -m pytest -q tests/test_repair.py` for offline checks with simulated Docker and providers.

## Generate code

With the API running, open `http://127.0.0.1:8000/docs` and expand `POST /generate` to inspect response examples. To check validation without calling a model, use **Try it out** with a blank task and select **Execute**. Expect HTTP 422 with a text message in `detail`.

In a second PowerShell window, send a task with `language` set to `python` or `javascript`.

```powershell
$body = @{ task = 'Write a function that sums two integers'; language = 'python' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/generate -ContentType 'application/json; charset=utf-8' -Body $body
```

The response contains `language`, `code` and `provider`. Errors have a `detail` message. HTTP 422 indicates invalid input, 503 invalid configuration, 502 a provider failure or empty response, and 504 a timeout. Do not execute returned code on the host.

For PB-1 acceptance, try at least five tasks per provider across both languages. For example, request a list sum, palindrome check, word counter, temperature conversion and sorted deduplication. Record the model, task, language, response status and manual inspection outcome without storing keys or executing the output.

## Project documentation

1. Check [current status](STATUS.md) for active work and blockers.
2. Use the [task map](ARCHITECTURE.md#task-map) to find existing files and proposed locations.
3. Follow the [working rules](AGENTS.md) before making changes.

Documentation is in English. Workspace text lives in the [Russian locale](frontend/src/locales/ru.json). Kazakh and English translations are planned.

## Local readiness checks

Run the sandbox checks offline with `.\.venv\Scripts\python.exe -m pytest -q tests/sandbox tests/test_testing.py`. These tests simulate Docker. See [PB-2 evidence](docs/sandbox-policy.md) for the separate live checks and timing results.

### Recover an interrupted diagnostic

After the original controller has stopped, list diagnostics in the intended Docker context. Identify the abandoned check by its full ID and `aicv-check-` name.

```powershell
docker ps --all --no-trunc --filter label=ai-codeverifier.check --format '{{.ID}} {{.Names}} {{.State}}'
```

To remove one abandoned diagnostic, replace `FULL_CONTAINER_ID` with its full 64-character ID. Run from the repository root.

```powershell
.\.venv\Scripts\python.exe -m backend.app.sandbox.recovery FULL_CONTAINER_ID
```

The command checks the ID, name, label and state. It removes only a matching created or exited diagnostic. If the diagnostic is running, let it exit before retrying. See [recovery limitations](docs/sandbox-policy.md#manual-recovery).

On Windows, `docker --version` checks the CLI and `docker info` checks engine connectivity. `Get-Command ollama` checks whether PowerShell can find Ollama. If the server uses the default local address, `curl.exe --max-time 4 http://127.0.0.1:11434/api/version` checks whether it responds.
