# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Docker (preferred for full-stack dev)
docker compose up --build          # Build and start all services
docker compose down -v             # Stop and remove volumes

# API (from api/)
uv sync                            # Install Python deps
uv run uvicorn main:app --reload   # Dev server at http://localhost:8000
uv run pytest                      # All tests
uv run pytest tests/test_api.py    # Single test file
uv run ruff check .                # Lint Python

# Frontend (from web/)
npm install
npm run dev                        # Dev server at http://localhost:5173
npm run check                      # Svelte + TypeScript type-check
npm run lint                       # ESLint
npm run format                     # Prettier (write)
npm run format:check               # Prettier (check only, for CI)
npm run build                      # Production build
npm run test                       # Run vitest tests

# Docker — hot reload dev mode
docker compose watch               # Sync API files + rebuild web on changes

# Repo-level (root)
npm run commitlint                 # Validate last commit message
```

## Architecture

```
SvelteKit (localhost:5173)  →  FastAPI (localhost:8000)  →  PostgreSQL (Docker) / SQLite (local)
       browser                   proxied via /api                   todo.db or pgdata volume
```

In dev (without Docker), Vite proxies `/api/*` to `localhost:8000` (strips the `/api` prefix) — never hardcode `localhost:8000` in frontend code. In Docker, Nginx serves the static SvelteKit build and forwards `/api/` to the `api` service.

The API runs on **PostgreSQL** when `DATABASE_URL` is set (Docker), and falls back to **SQLite** (`api/todo.db`) for local development.

### API layer (`api/`)

- `database.py` — engine, session factory, `get_db` dependency
- `models.py` — SQLAlchemy ORM: `User`, `Todo` (+ `parent_id`, `assigned_to`, `progress`), `TodoDependency`
- `schemas.py` — Pydantic v2: `TodoCreate/Update/Response`, `UserCreate/Response`, `TokenResponse`, `DependencyCreate/Response`
- `crud.py` — pure DB functions: todos, users, sous-tâches, dépendances, `_recalculate_progress`
- `auth.py` — JWT (PyJWT) + bcrypt: hash/verify password, create/decode token, FastAPI dependencies
- `main.py` — route definitions: todos, auth, avatar, subtasks, dependencies; JSON structured logging; `/health` endpoint

### Frontend (`web/src/`)

- `routes/+page.svelte` — single page; auth state, todos, login panel, filtres
- `lib/components/TodoItem.svelte` — todo row: toggle, edit, delete, avatar assigné, progress bar, bouton subtasks
- `lib/components/LoginForm.svelte` — formulaire login / register
- `lib/components/SubtaskList.svelte` — liste sous-tâches inline
- `lib/api.ts` — typed fetch client: auth, todos, subtasks, dependencies; inject `Authorization: Bearer`
- `lib/auth.ts` — `persistToken`, `clearToken`, `loadPersistedToken` (localStorage)
- `lib/types.ts` — shared TypeScript types: `Todo`, `User`, `TokenResponse`, `DependencyInfo`, etc.

## Key conventions

**Svelte**: Use Svelte 5 runes only (`$state`, `$derived`, `$effect`, `$props`). Never mix with legacy `$:` reactive syntax.

**Commits**: Gitmoji format (`✨ Add feature`) or Conventional Commits (`feat(scope): description`). Use `bun run commit` for interactive selection.

**Git strategy**: Rebase-only. Never commit directly to `main` or `develop`; always branch from `develop`.

**Tests**: API tests use in-memory SQLite via `conftest.py` fixtures — no live DB needed. pytest-cov enforces ≥80% coverage. BDD specs use pytest-bdd (Python) and @amiceli/vitest-cucumber (TypeScript) — see `docs/PARTIE4_BDD_SPEC_DRIVEN.md`. Frontend tests use vitest with mocks in `web/tests/mocks/`.

**Code quality**: Ruff for Python lint; ESLint + Prettier for TypeScript/Svelte. Run `npm run lint` and `npm run format:check` in `web/` before committing frontend changes.

**Commits**: Conventional Commits format enforced by commitlint (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `build`, `revert`). Validated in CI on every PR.

**Observability**: API emits structured JSON logs (via python-json-logger) to stdout. `GET /health` checks DB connectivity — used as Docker healthcheck for the `api` service.

**MCP**: A `postgres` MCP server is configured in `.mcp.json`, connected to `localhost:5432/tododb` — use it to inspect the DB directly when Docker is running.

**Environment**: Copy `.env.example` to `.env` at the repo root before running Docker. The `docker-compose.override.yml` exposes PostgreSQL on port 5432 for local access.

## Skills (auto-triggered)

These run automatically after you modify the relevant files — no need to invoke them manually:

| Skill | Trigger | What it does |
|-------|---------|--------------|
| `/project:check-api` | After editing `api/*.py` | `ruff check` + `pytest` (with coverage ≥80%) |
| `/project:check-web` | After editing `web/src/**` | `npm run check` + `npm run lint` + `npm run test` |
| `/project:check-docker` | After editing `Dockerfile`/`docker-compose*`/`nginx.conf` | `docker compose config` + `build` |

## Commands (manual)

| Command | Purpose |
|---------|---------|
| `/project:stack-reset` | Stop containers, wipe volumes, rebuild from scratch |
| `/project:db-seed` | Populate the DB with 5 sample todos for UI testing |

## Security hooks

Four `PreToolUse` hooks run automatically (configured in `.claude/settings.json`):

| Hook | Trigger | Blocks |
|------|---------|--------|
| `check-secrets-bash.sh` | Every Bash call | `git add .env`, `rm .gitignore` |
| `check-secrets-write.sh` | Every Write call | Writing to `.env` files, hardcoded secret patterns |
| `check-secrets-edit.sh` | Every Edit call | Editing `.env` files, injecting secrets via `new_string` |
| `run-specs-pre-edit.sh` | Every Write + Edit call | Blocks if BDD specs fail (Python or frontend, based on file path) |

## MCP servers

Configured in `.mcp.json` — requires Docker running for `postgres` and `GITHUB_TOKEN` env var for `github`:

| Server | Tool prefix | Use for |
|--------|-------------|---------|
| `postgres` | `mcp__postgres__query` | Inspect live DB (`docker compose up -d db` first) |
| `fetch` | `mcp__fetch__fetch` | Test API endpoints, fetch external documentation |
| `github` | `mcp__github__*` | PR management, issues, code review |

## Full documentation

Detailed guides are in `docs/`:

- `docs/AGENTS.md` — AI-specific rules and pre-commit checklist
- `docs/TECHNICAL_GUIDE.md` — complete implementation reference (models, schemas, endpoints, api.ts)
- `docs/CONVENTIONS.md` — naming, Git, testing, BDD conventions
- `docs/DESIGN_SYSTEM.md` — Tailwind v4 tokens and component patterns
- `docs/PARTIE2_SKILLS_HOOKS_MCP.md` — skills, commands, hooks, MCP servers
- `docs/PARTIE3_INFRASTRUCTURE.md` — 8 infrastructure pillars (testing, CI, Docker, observability…)
- `docs/PARTIE4_BDD_SPEC_DRIVEN.md` — BDD setup, Gherkin specs, step definitions, PreToolUse hook
