# AI-CodeVerifier

AI-CodeVerifier is a student capstone project. The goal is to turn a task description into Python or JavaScript, run tests in an isolated container, and use failures to guide repairs.

The project is starting from scratch. There is no runnable application or test suite yet. Installation, run and test commands will be added with the first implementation.

## Project documentation

1. Check [current status](STATUS.md) for active work and blockers.
2. Use the [task map](ARCHITECTURE.md#task-map) to find existing files and proposed locations.
3. Follow the [working rules](AGENTS.md) before making changes.

Documentation is in English. The first UI will use Russian locale files with Kazakh and English planned.

## Local readiness checks

On Windows, `docker --version` checks the CLI and `docker info` checks engine connectivity. `Get-Command ollama` checks whether PowerShell can find Ollama. If the server uses the default local address, `curl.exe --max-time 4 http://127.0.0.1:11434/api/version` checks whether it responds.
