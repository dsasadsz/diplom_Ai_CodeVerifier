Create `ARCHITECTURE.md` in the repository root, in English. It is a navigation map: a future agent must be able to find which file to edit without reading the whole project. Do not write or change application code in this task.

## How to explore
Read `AGENTS.md`, list files (`git ls-files`; skip dependencies and build output), then use grep for routes, classes, functions and config keys. Read only the line ranges you need. Never open `.env`.

## Required structure, in this order
1. This section, copied verbatim, at the very top:

# Context economy
- Search with grep first, then read only the needed line range (offset/limit).
- Do not read large files or logs in full.
- Trim command output: head, tail, filter for relevant lines.
- Do not re-read what was already read in this session, unless it has changed.

2. **How to use this file**: find your task in the task map, open only the listed files. If the map disagrees with the code, trust the code and fix the map.
3. **Task map** (most important): table `Task | Files to edit | Key symbols | Related tests | Status`. Cover at least: generation, LLM provider, prompts, sandbox, test run, self-repair, API schemas, config, each UI screen, UI texts, database, auth.
4. **File tree** with a one-line purpose per file.
5. **Request flow**: `/generate`, `/test`, `/repair`, a few lines each, naming the functions involved.
6. **LLM providers**: both must work, selected by `LLM_PROVIDER=openai|ollama` in `.env`. One shared interface (`generate`, `repair`); no provider-specific code outside the LLM module. Settings: `OPENAI_API_KEY`, `OPENAI_MODEL`, `OLLAMA_BASE_URL` (default `http://localhost:11434`), `OLLAMA_MODEL`, `LLM_TIMEOUT_S`.
7. **Commands**: install, run, test, for each provider.
8. **Sandbox rules**: the security requirements from `AGENTS.md`, briefly.

## Rules for the content
- Mark each entry `done`, `partial` or `planned`. Verify in code; never describe planned or demo-only features as done.
- If code does not exist yet, propose a path and mark it `planned`.
- Reference files and symbol names, not line numbers (they go stale).
- At most 150 lines. No long code blocks, no copies of other docs.
- Finally, add to `AGENTS.md`: "Read ARCHITECTURE.md before exploring. Update it in the same change when files are added, moved or removed."

Reply with a short summary and any open questions.
