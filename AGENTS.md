# AGENTS.md

Main guide for AI assistants working on this repository.

**Full documentation**: [`docs/AGENTS.md`](docs/AGENTS.md)

## What this project is

A To-Do application — **FastAPI** REST API (Python + SQLAlchemy) + **SvelteKit** frontend (Svelte 5
runes + Tailwind v4). Two run modes:

- **Docker** (recommended): `docker compose up --build` — PostgreSQL + API + Nginx-served static web
- **Local dev**: API on `:8000` + Vite dev server on `:5173`, SQLite fallback, Vite proxies `/api/*`

## Quick commands

```bash
# Docker (full stack)
docker compose up --build       # Build and start all services
docker compose up --build -d    # Background
docker compose down -v          # Stop and remove volumes
docker compose logs -f api      # Follow API logs

# API (from api/)
uv sync                         # Install Python deps
uv run uvicorn main:app --reload
uv run pytest                   # All tests (uses in-memory SQLite, no live DB needed)
uv run ruff check .             # Lint Python

# Frontend (from web/)
npm install
npm run dev                     # http://localhost:5173
npm run check                   # Svelte + TypeScript type-check
npm run test                    # Run vitest tests

# Repo-level tooling (root) — NOTE: scripts vides dans package.json, non fonctionnels
# bun run lint / bun run commit doivent être configurés avant usage
```

## MCP servers

Three servers configured in `.mcp.json` (activate via `enabledMcpjsonServers` in `.claude/settings.local.json`):

| Server | Requires | Use for |
|--------|----------|---------|
| `postgres` | Docker (`docker compose up -d db`) | Inspection directe DB |
| `fetch` | — | Tester les endpoints API, fetcher de la doc |
| `github` | `GITHUB_TOKEN` dans le shell | PRs, issues, code review |

## Skills (auto-déclenchées)

Définies dans `.claude/commands/` — l'IA les invoque automatiquement après modification des fichiers ciblés :

| Skill | Déclenché après modification de | Action |
|-------|----------------------------------|--------|
| `/project:check-api` | `api/*.py` | `ruff check` + `pytest` |
| `/project:check-web` | `web/src/**` | `npm run check` + `npm run test` |
| `/project:check-docker` | `Dockerfile*`, `docker-compose*`, `nginx.conf` | `docker compose config` + `build` |

## Commands (manuelles)

| Commande | Rôle |
|----------|------|
| `/project:stack-reset` | Arrêt containers + suppression volumes + rebuild complet |
| `/project:db-seed` | Insère 5 todos de test (mix actifs/complétés) |

## Security hooks

Trois hooks `PreToolUse` configurés dans `.claude/settings.json` — s'exécutent automatiquement :

| Hook | Sur | Bloque |
|------|-----|--------|
| `check-secrets-bash.sh` | Bash | `git add .env*`, `rm .gitignore` |
| `check-secrets-write.sh` | Write | Écriture dans `.env`, secrets hardcodés |
| `check-secrets-edit.sh` | Edit | Édition de `.env`, injection de secrets |

## Essential rules

1. **Always consult** `docs/AGENTS.md` before any modification
2. **Svelte 5 runes only** — never use legacy `$:` reactive syntax
3. **Never hardcode `localhost:8000`** in frontend — always go through the `/api` Vite proxy
4. **Update** documentation when making changes
5. **Never** commit secrets or `.env` files
6. **Run checks** before committing: `bun run lint` + `cd web && npm run check`
