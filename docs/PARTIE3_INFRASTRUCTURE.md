# Partie 3 — Infrastructure : les 8 piliers

Ce document explique ce qui a été mis en place pour couvrir les 8 piliers d'infrastructure
sur le projet Todo App (FastAPI + SvelteKit + PostgreSQL + Docker).

---

## Vue d'ensemble

| # | Pilier | Outils mis en place | Statut |
|---|--------|---------------------|--------|
| 1 | Testing | pytest-cov (≥ 80%), pytest-bdd, vitest, @amiceli/vitest-cucumber | ✅ |
| 2 | Documentation | Swagger auto, `/health` dans Swagger, docstrings | ✅ |
| 3 | Code Quality | Ruff (Python), ESLint 9 + Prettier (TS/Svelte) | ✅ |
| 4 | Build Systems | Dockerfile multi-stage API + web | ✅ |
| 5 | Dev Environment | docker compose watch, uvicorn --reload | ✅ |
| 6 | Observability | Logs JSON structurés, `/health`, healthcheck Docker | ✅ |
| 7 | Security | Hooks anti-secrets, non-root Docker, réseau interne | ✅ |
| 8 | Standards | .editorconfig, commitlint, Conventional Commits, CI | ✅ |

---

## Pilier 1 — Testing

**Objectif :** garantir que le code est testé et que la couverture ne régresse pas.

### Ce qui existait

- Tests API avec `pytest` et `TestClient` FastAPI
- Tests frontend avec `vitest`
- Fixtures en SQLite in-memory (pas de vraie base nécessaire)

### Ce qui a été ajouté

**pytest-cov** — rapport de couverture automatique à chaque `uv run pytest` :

```
Name          Stmts   Miss  Cover
-----------------------------------
auth.py          28      5    82%
crud.py          67      6    91%
main.py          95     11    88%
models.py        20      0   100%
schemas.py       21      0   100%
TOTAL           231     22    90%
Required test coverage of 80% reached.
```

**pytest-bdd** — specs BDD en Gherkin (Partie 4) :

```
tests/features/login_avatar.feature         (5 scénarios)
tests/features/subtasks_dependencies.feature (3 scénarios)

pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py
8 passed
```

**Configuration dans `api/pyproject.toml` :**

```toml
[tool.pytest.ini_options]
addopts = "-ra -q --cov=. --cov-report=term-missing --cov-fail-under=80"

[tool.coverage.run]
omit = ["tests/*", ".venv/*"]
```

Le seuil à 80% est un filet de sécurité : si une nouvelle fonction n'est pas testée,
le pipeline CI échoue. Le projet tourne actuellement à **≥ 88%**.

---

## Pilier 2 — Documentation

**Objectif :** que l'API soit autodocumentée et que l'état de santé soit observable.

### Swagger automatique

FastAPI génère automatiquement la documentation OpenAPI sur `/docs` (Swagger UI)
et `/redoc`. Chaque endpoint est documenté par sa docstring Python.

### Endpoint `/health`

Ajouté dans `api/main.py`. Apparaît dans Swagger sous le tag `monitoring`.

```
GET /health → 200 {"status": "ok", "database": "ok"}
            → 503 {"detail": "Database unavailable"}
```

Il pinge la base de données (`SELECT 1`) à chaque appel. Utilisé par :
- Le healthcheck Docker (`docker compose ps` affiche l'état)
- Des outils externes (Uptime Kuma, Grafana, etc.)
- Le service `web` qui attend que l'API soit `healthy` avant de démarrer

---

## Pilier 3 — Code Quality

**Objectif :** un style cohérent et détection des erreurs avant le commit.

### Python — Ruff

Ruff était déjà en place. Il combine lint et vérification de style en un seul outil,
bien plus rapide que flake8 + isort + pycodestyle séparés.

```bash
cd api && uv run ruff check .
```

### TypeScript / Svelte — ESLint + Prettier

**Nouveaux fichiers :**

- `web/eslint.config.js` — configuration ESLint 9 (format flat config, compatible Svelte 5)
- `web/.prettierrc` — formatage Prettier

**Nouveaux scripts dans `web/package.json` :**

```json
"lint":          "eslint .",
"format":        "prettier --write .",
"format:check":  "prettier --check ."
```

**Stack ESLint retenu :**
- `@eslint/js` — règles JavaScript de base
- `typescript-eslint` — support TypeScript
- `eslint-plugin-svelte` — règles spécifiques Svelte 5

Prettier formate TypeScript, Svelte et JSON avec des règles cohérentes
(singleQuote, semi, tabWidth 2). Lors de l'ajout de Prettier, 9 fichiers
existants ont été reformatés automatiquement.

---

## Pilier 4 — Build Systems

**Objectif :** images Docker optimisées — petite taille, surface d'attaque réduite.

### Web — déjà multi-stage

Le `web/Dockerfile` était déjà optimisé :
- Stage `builder` : Node.js + npm build
- Stage `runtime` : nginx-unprivileged servant le dossier `build/`

### API — passage en multi-stage

L'`api/Dockerfile` original était single-stage : pip et uv restaient dans l'image finale.

**Avant :**
```dockerfile
FROM python:3.12-slim
RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
```

**Après (multi-stage) :**
```dockerfile
# Stage 1: builder — pip + uv + installation des dépendances
FROM python:3.12-slim AS builder
WORKDIR /build
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Stage 2: runtime — uniquement le .venv, sans pip ni uv
FROM python:3.12-slim AS runtime
RUN useradd --create-home appuser
WORKDIR /app
COPY --from=builder /build/.venv /app/.venv
COPY --chown=appuser:appuser . .
USER appuser
ENV PATH="/app/.venv/bin:$PATH"
```

Bénéfices :
- **pip et uv absents** de l'image de production (surface d'attaque réduite)
- **Rebuild plus rapide** : si seul le code applicatif change, le stage `builder`
  est servi depuis le cache
- **Image plus légère** : les outils d'installation ne sont pas embarqués

---

## Pilier 5 — Dev Environment

**Objectif :** modifier le code et voir les changements immédiatement, même sous Docker.

### Sans Docker (mode local)

- API : `uv run uvicorn main:app --reload` — uvicorn détecte les `.py` modifiés
- Frontend : `npm run dev` — Vite HMR (Hot Module Replacement) en temps réel

### Avec Docker — `docker compose watch`

Ajouté dans `docker-compose.override.yml`. Activé par :

```bash
docker compose watch
```

| Service | Fichiers surveillés | Action |
|---------|---------------------|--------|
| `api` | `./api/*.py` | `sync` vers `/app` — uvicorn `--reload` prend le relais |
| `api` | `pyproject.toml`, `uv.lock` | `rebuild` du conteneur |
| `web` | `web/src/` | `rebuild` (build statique + rechargement nginx) |
| `web` | `web/package.json` | `rebuild` |

La commande `api` est remplacée dans l'override par `uvicorn ... --reload`
pour que le sync de fichiers déclenche un rechargement immédiat.

---

## Pilier 6 — Observability

**Objectif :** savoir ce qui se passe dans l'application sans avoir à y attacher un debugger.

### Logs JSON structurés

**Package :** `python-json-logger` (ajouté dans `api/pyproject.toml`)

Au démarrage de l'API, un handler JSON est installé sur le logger root Python.
Chaque ligne de log est un objet JSON parseable par Datadog, Loki, CloudWatch, etc.

```json
{"asctime": "2026-06-25T09:29:45Z", "name": "main", "levelname": "INFO",
 "message": "http_request", "method": "GET", "path": "/todos",
 "status": 200, "duration_ms": 4.2}
```

Un **middleware HTTP** dans `main.py` logue toutes les requêtes entrantes :
`method`, `path`, `status`, `duration_ms`.

### Healthcheck Docker

**Avant :** seul le service `db` avait un healthcheck.

**Après :** le service `api` en a un aussi, basé sur l'endpoint `/health` :

```yaml
healthcheck:
  test: ["CMD-SHELL", "python -c \"import urllib.request;
         urllib.request.urlopen('http://localhost:8000/health')\""]
  interval: 10s
  timeout: 5s
  retries: 3
  start_period: 15s
```

La chaîne de dépendances est maintenant complète :

```
web démarre seulement quand api est healthy
api démarre seulement quand db est healthy
db est healthy quand pg_isready répond
```

---

## Pilier 7 — Security

**Objectif :** empêcher les secrets d'être commités ou écrits par l'IA.

Ce pilier était déjà couvert avant cette session. Récapitulatif :

### Hooks Claude Code (PreToolUse)

Trois scripts Bash dans `.claude/hooks/` s'exécutent avant chaque appel d'outil :

| Hook | Outil surveillé | Ce qu'il bloque |
|------|----------------|-----------------|
| `check-secrets-bash.sh` | Bash | `git add .env*`, `rm .gitignore` |
| `check-secrets-write.sh` | Write | Écriture dans `.env`, `.env.local`, `.env.production` + 7 patterns de secrets |
| `check-secrets-edit.sh` | Edit | Même logique sur les éditions de fichiers existants |

Patterns détectés : `PASSWORD=`, `SECRET=`, `API_KEY=`, `ACCESS_TOKEN=`,
clés Anthropic (`sk-`), tokens GitHub (`ghp_`), clés AWS (`AKIA`).

### Docker — bonnes pratiques de sécurité

- Utilisateur non-root dans les deux images (`appuser` pour l'API, `nginx` pour le web)
- Réseau `backend` marqué `internal: true` — la DB n'est pas accessible depuis le host
- Healthchecks sur `db` et `api` — pas de démarrage en état inconnu

---

## Pilier 8 — Standards

**Objectif :** un projet cohérent que plusieurs développeurs peuvent rejoindre sans friction.

### .editorconfig

Déjà présent. Garantit charset UTF-8, fins de lignes LF, indentation par espaces
(2 pour YAML/JS/TS, 4 pour Python), newline finale — dans tous les éditeurs.

### Commitlint — Conventional Commits

**Nouveau fichier :** `commitlint.config.js` à la racine.

```js
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'type-enum': [2, 'always', [
      'feat', 'fix', 'docs', 'style', 'refactor',
      'perf', 'test', 'chore', 'ci', 'build', 'revert'
    ]]
  }
};
```

Format attendu :
```
feat(api): add pagination to GET /todos
fix(web): prevent double submit on create form
ci: add ESLint job to workflow
```

### CI GitHub Actions — `.github/workflows/ci.yml`

Trois jobs s'exécutent sur chaque push et PR vers `main` et `develop` :

```
┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐
│   api-lint-test     │  │   web-lint-test      │  │   commit-lint       │
│                     │  │                     │  │   (PRs uniquement)  │
│ • uv run ruff check │  │ • npm run check     │  │                     │
│ • uv run pytest     │  │ • npm run lint      │  │ • commitlint        │
│   (cov ≥ 80%)       │  │ • npm run test      │  │   --from base.sha   │
└─────────────────────┘  └─────────────────────┘  └─────────────────────┘
```

Les trois jobs tournent **en parallèle** — feedback rapide.

---

## Résumé des fichiers créés ou modifiés

### Nouveaux fichiers

| Fichier | Pilier | Rôle |
|---------|--------|------|
| `web/eslint.config.js` | 3 | ESLint 9 flat config |
| `web/.prettierrc` | 3 | Prettier config |
| `commitlint.config.js` | 8 | Règles Conventional Commits |
| `.github/workflows/ci.yml` | 8 | Pipeline CI complet |

### Fichiers modifiés

| Fichier | Pilier | Ce qui a changé |
|---------|--------|-----------------|
| `api/main.py` | 2, 6 | Endpoint `/health`, logs JSON, middleware HTTP |
| `api/pyproject.toml` | 1, 6 | `python-json-logger`, `pytest-cov`, config coverage |
| `api/Dockerfile` | 4 | Passage en multi-stage (builder → runtime) |
| `docker-compose.yml` | 6 | Healthcheck API, `web` dépend de `api` healthy |
| `docker-compose.override.yml` | 5 | `develop.watch` pour hot reload |
| `web/package.json` | 3 | Scripts `lint`, `format`, `format:check` + dépendances |
| `package.json` (racine) | 8 | Ajout `commitlint` |
| `CLAUDE.md` | — | Mis à jour pour refléter tous les changements |
