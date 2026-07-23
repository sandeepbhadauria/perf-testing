# CLAUDE.md

## Project Overview

Locust is an open-source performance/load testing tool. Users write test scenarios in Python, and Locust simulates concurrent users hitting a target system, reporting throughput, response times, and errors via a web UI or CLI.

## Stack

- **Python >= 3.10** (backend, CLI, test framework)
- **Flask** — serves the web UI and REST API
- **gevent** — cooperative concurrency; each simulated user is a greenlet
- **ZeroMQ + msgpack** — master/worker distributed communication
- **React + TypeScript** — web UI (in `locust/webui/`)
- **Hatch + hatch-vcs** — Python build system
- **uv** — dependency management and virtualenv
- **Yarn 4** — frontend package manager

## Quick Start

```bash
# Install Python deps
uv sync

# Run locust with an example file
uv run locust -f examples/basic.py
# Web UI opens at http://localhost:8089

# Run tests
pytest locust/test

# Build frontend (needed for full package build)
yarn webui:install && yarn webui:build

# Full package build
make build
```

## Project Structure

```
locust/                  # Python package
  __init__.py            # gevent monkey-patching (runs at import time)
  main.py               # CLI entry point
  runners.py            # LocalRunner, MasterRunner, WorkerRunner
  web.py                # Flask REST API + web UI serving
  stats.py              # Statistics collection and reporting
  dispatch.py           # User dispatch algorithm across workers
  clients.py            # HTTP client wrappers
  user/                 # User class hierarchy (HttpUser, FastHttpUser, etc.)
  rpc/                  # ZeroMQ master<->worker RPC layer
  webui/                # React frontend (has its own CLAUDE.md)
  test/                 # Python unit tests
  contrib/              # Optional integrations (OTel, etc.)
examples/               # Example locustfiles
docs/                   # Sphinx documentation
pytest_locust/          # pytest plugin for running locustfiles as pytest tests
```

## Key Architecture Concepts

- **Monkey-patching**: `locust/__init__.py` calls `gevent.monkey.patch_all()` at import time. Skip with `LOCUST_SKIP_MONKEY_PATCH=1`. The custom ruff isort config ensures `import locust` always comes first.
- **Runner hierarchy**: `Runner` (base) -> `LocalRunner` (single-process) / `DistributedRunner` -> `MasterRunner` / `WorkerRunner`
- **State machine**: `STATE_INIT -> STATE_SPAWNING -> STATE_RUNNING -> STATE_STOPPING -> STATE_STOPPED`
- **pytest_locust plugin**: Enables locustfiles to run under both `pytest` (with `--host`) and `locust` CLI. Provides `session` and `fastsession` fixtures.

## Code Conventions

### Python

- **Line length**: 120 characters
- **Import order** (enforced by ruff): `__future__` -> `locust` -> stdlib -> third-party -> local. The custom `locust` section ensures monkey-patching happens before stdlib imports in locustfiles.
- **Type annotations**: Used widely. Modern syntax (`list[str]`, `X | None`) via `from __future__ import annotations`.
- **Naming**: PascalCase classes, snake_case functions, UPPER_SNAKE_CASE constants, leading underscore for private.
- **Docstrings**: Sphinx `:param name:` style on public APIs. Not required on every method.
- **Linting**: `ruff` (format + check) and `mypy`. Run via `ruff check .` and `ruff format --check`.

### Testing

- **Framework**: Mostly `unittest.TestCase` subclasses (not pytest-style), though `pytest.mark.parametrize` is used in newer tests.
- **Base classes** in `locust/test/testcases.py`: `LocustTestCase` (creates Environment + LocalRunner), `WebserverTestCase` (spins up Flask on random port).
- **Utilities** in `locust/test/util.py`: `temporary_file()`, `patch_env()`, `get_free_tcp_port()`, `create_tls_cert()`.
- **Test naming**: `test_<module>.py` files, `TestXxx` classes, `test_descriptive_name` methods.
- **Test deps**: `cryptography`, `pyquery`, `retry`.

### Pre-commit

- `ruff` linter with `--fix`
- `ruff-format` formatter
- `yarn lint` for webui files

## CI

- Python test matrix: 3.10-3.14 on Ubuntu + Windows integration
- Frontend: `yarn test`, `yarn lint`, `yarn type-check`
- Docker builds (standard + OTel variant)
- Docs build with Sphinx
- Publishing: PyPI, Docker Hub, npm (`locust-ui` package)

## Workflows

### Tester → Builder Pattern

Implementation tasks follow a test-first workflow using two agent personas:

1. **Tester** (`.claude/agents/tester.md`) — reads the spec and application source, writes failing tests. Never touches application code. Has the `design-tests` skill loaded for scoping tests across four categories: interface contracts, invariants, error boundaries, integration seams.

2. **Builder** (`.claude/agents/builder.md`) — reads the failing tests and spec, implements the minimum application code to make them pass. Never touches test files. Flags ambiguities rather than deciding autonomously.

### Reviewer Personas

After the builder's implementation passes tests, spawn the relevant reviewer personas to verify against the spec's acceptance criteria:

3. **Backend Reviewer** (`.claude/agents/reviewer-backend.md`) — checks Python changes for correctness, convention compliance, architecture alignment, and test coverage. Produces a severity-rated report.

4. **Frontend Reviewer** (`.claude/agents/reviewer-frontend.md`) — checks React/TypeScript changes for correctness, hook safety, convention compliance, and component test coverage. Produces a severity-rated report.

5. **Security Reviewer** (`.claude/agents/reviewer-security.md`) — checks all changes for injection risks, unsafe data handling, DoS vectors, and dependency safety. Produces a severity-rated report.

Spawn only the reviewers whose domain was touched (e.g., skip frontend reviewer for a pure backend change). Each reviewer cross-references the spec's acceptance criteria and flags any that are unmet or partially met. Fix `critical` and `warning` findings before marking the task complete.

### How to use

- Feature specs live in `specs/` (see `specs/template.md` for the structure).
- Tasks are broken down in `tasks.md` with explicit dependencies and verification criteria.
- For each task: spawn the tester persona first to write contract tests, then the builder persona to implement. After tests pass, spawn the relevant reviewer personas to validate. Update the task status in `tasks.md` when done.
- If a design question arises during implementation that the spec doesn't cover, stop and ask.

### Test-design skill

`.claude/skills/design-tests/SKILL.md` documents what to look for in each test category, with Locust-specific examples. It loads automatically with the tester persona.

## Common Commands

| Task | Command |
|------|---------|
| Install deps | `uv sync` |
| Run locust | `uv run locust -f <locustfile>` |
| Run all tests | `pytest locust/test` |
| Run single test | `pytest locust/test/test_main.py -x` |
| Lint | `ruff check .` |
| Format | `ruff format .` |
| Type check | `mypy locust/` |
| Build frontend | `yarn webui:install && yarn webui:build` |
| Build package | `make build` |
| Build docs | `make build_docs` |
