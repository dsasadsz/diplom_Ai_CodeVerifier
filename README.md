# AI-CodeVerifier

AI-CodeVerifier is a student capstone project. The goal is to turn a task description into Python or JavaScript, run tests in an isolated container, and use failures to guide repairs.

The FastAPI backend implements `POST /generate`. The Russian Workspace prototypes display the returned source without executing it. Five live OpenRouter responses were reviewed manually. See [verification results](STATUS.md#done). Automated submission testing and repair are planned.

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

Generation uses your configured provider. Keep sensitive information out of tasks. Run `.\.venv\Scripts\python.exe -m pytest -q tests/test_workspace.py` for offline preview checks. For a manual comparison, open each URL separately and use the same task and language.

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

Run the sandbox policy and lifecycle tests offline from the repository root with `.\.venv\Scripts\python.exe -m pytest -q tests/sandbox`. The tests simulate Docker. See [PB-2 evidence](docs/sandbox-policy.md) for the separate live checks and timing results. The application cannot run submitted code yet.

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
