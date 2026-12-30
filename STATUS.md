# Project status

## In progress

- PB-1 is partial. OpenRouter uses `nvidia/nemotron-3.5-lightning:free`. Ollama is deferred. No active edits.
- Relevant files include [generation](backend/app/api/generate.py), [providers](backend/app/llm/factory.py), [configuration](backend/app/config.py) and the [manual checklist](README.md#generate-code).

## Done

- Switched from Super VL after NVIDIA returned 404. Lightning returned HTTP 200 on all five live `/generate` tasks. Manual source review matched each request. Generated code was never executed.
- Python tasks included integer addition (10.9 s), lowercase word counts (9.0 s) and sorted distinct integers (8.3 s).
- JavaScript tasks included a case-insensitive ASCII palindrome check ignoring punctuation and spaces (25.1 s) and Celsius conversion (15.9 s).

- Implemented `POST /generate` for Python and JavaScript. The endpoint returns source text without executing it.
- 26 offline tests passed across [API](tests/test_generate.py) and [adapter](tests/test_providers.py) suites, including OpenRouter model selection and key isolation.
- Playwright confirmed 422 for a blank task and 502 for unavailable Ollama in Swagger UI. Corrected and verified the documented 422, 502, 503 and 504 response shapes.

- Initial inventory on 2026-12-31. Only [AGENTS.md](AGENTS.md) and the [architecture prompt](PROMPT_create_architecture.md) were supplied. The confirmed GitHub repository was empty.
- Pushed the initial README and ignore rules to main in `9737a02`.
- Documented the [workflow](AGENTS.md#when-to-read-and-update-docs) and [planned architecture](ARCHITECTURE.md#task-map) in `100174e`. Russian UI text belongs in locale files. Kazakh and English will follow. Documentation is in English.
- Linked the [README](README.md) and moved detailed baseline observations to the [archive](docs/status-archive.md).
- GitHub and Context7 responded. Playwright verified keyboard navigation on a temporary local directory listing.

## Next

- Direct OpenAI and Ollama each still need five live tasks for the original PB-1 criteria. OpenRouter was tested separately.
- PB-2 through PB-4, sandbox testing, repair, product UI, persistence and evaluation remain planned.

## Blockers

- Direct OpenAI access remains unverified.
- Docker Desktop 4.99.0 and CLI 29.9.3 are installed. The service is stopped and the Linux engine was unreachable.
- Ollama was not detected on the Windows host. No process or response at `127.0.0.1:11434`. Local provider checks remain pending.
