# Project status

## In progress

- PB-1 is partial on `feature/pb-1-generate`. OpenRouter generation is blocked upstream. Ollama is deferred.
- Relevant files include [generation](backend/app/api/generate.py), [providers](backend/app/llm/factory.py), [configuration](backend/app/config.py) and the [manual checklist](README.md#generate-code).

## Done

- Implemented `POST /generate` for Python and JavaScript. The endpoint returns source text without executing it.
- 26 offline tests passed across [API](tests/test_generate.py) and [adapter](tests/test_providers.py) suites, including OpenRouter model selection and key isolation.
- Playwright confirmed 422 for a blank task and 502 for unavailable Ollama in Swagger UI. Corrected and verified the documented 422, 502, 503 and 504 response shapes.

- Initial inventory on 2026-12-31. Only [AGENTS.md](AGENTS.md) and the [architecture prompt](PROMPT_create_architecture.md) were supplied. The confirmed GitHub repository was empty.
- Pushed the initial README and ignore rules to main in `9737a02`.
- Documented the [workflow](AGENTS.md#when-to-read-and-update-docs) and [planned architecture](ARCHITECTURE.md#task-map) in `100174e`. Russian UI text belongs in locale files. Kazakh and English will follow. Documentation is in English.
- Linked the [README](README.md) and moved detailed baseline observations to the [archive](docs/status-archive.md).
- GitHub and Context7 responded. Playwright verified keyboard navigation on a temporary local directory listing.

## Next

- Verify at least five tasks per real provider across Python and JavaScript. Record outcomes before closing PB-1.
- PB-2 through PB-4, sandbox testing, repair, product UI, persistence and evaluation remain planned.

## Blockers

- Live OpenRouter check for `nvidia/nemotron-3.5-super-vl:free`. The catalog listed one endpoint. Three attempts at the same Python addition task returned NVIDIA HTTP 404 (function not found), surfaced as HTTP 502 by `/generate`. No code was returned or executed. Four other tasks remain untried. Direct OpenAI access remains unverified.
- Docker Desktop 4.99.0 and CLI 29.9.3 are installed. The service is stopped and the Linux engine was unreachable.
- Ollama was not detected on the Windows host. No process or response at `127.0.0.1:11434`. Local provider checks remain pending.
