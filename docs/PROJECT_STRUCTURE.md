# Project Structure

## Directory Organization

```text
todo-app/
├── api/                                # FastAPI application
│   ├── main.py                         # API entry point and routes
│   ├── database.py                     # Database connection and session
│   ├── models.py                       # SQLAlchemy ORM models
│   ├── schemas.py                      # Pydantic validation schemas
│   ├── crud.py                         # CRUD operations
│   ├── pyproject.toml                  # Python dependencies (managed with uv)
│   ├── uv.lock                         # Locked dependency versions
│   └── AGENTS.md                       # API-specific AI agent guide
├── web/                                # SvelteKit + Tailwind v4 frontend
│   ├── src/
│   │   ├── app.html                    # HTML shell
│   │   ├── app.css                     # Tailwind entry (`@import "tailwindcss"`)
│   │   ├── app.d.ts                    # SvelteKit type augmentation
│   │   ├── lib/
│   │   │   ├── api.ts                  # Typed fetch client
│   │   │   ├── types.ts                # Shared TypeScript types
│   │   │   └── components/
│   │   │       └── TodoItem.svelte     # Single task row component
│   │   └── routes/
│   │       ├── +layout.svelte          # Root layout (imports Tailwind)
│   │       └── +page.svelte            # Main task list page
│   ├── tests/                          # Vitest unit tests
│   ├── package.json                    # Frontend dependencies and scripts (lint/format/test)
│   ├── eslint.config.js                # ESLint 9 flat config (TypeScript + Svelte)
│   ├── .prettierrc                     # Prettier config (singleQuote, semi, tabWidth 2)
│   ├── svelte.config.js                # SvelteKit configuration
│   ├── vite.config.ts                  # Vite config with `/api` proxy
│   ├── tsconfig.json                   # TypeScript configuration
│   ├── nginx.conf                      # Nginx config for Docker production build
│   └── AGENTS.md                       # Frontend-specific AI agent guide
├── .claude/                            # Claude Code configuration
│   ├── settings.json                   # Hooks de sécurité (PreToolUse sur Bash/Write/Edit)
│   ├── settings.local.json             # Config locale (enabledMcpjsonServers) — non committé
│   ├── commands/                       # Skills et slash commands
│   │   ├── check-api.md                # Skill auto : ruff + pytest après modif Python
│   │   ├── check-web.md                # Skill auto : npm check + test après modif Svelte/TS
│   │   ├── check-docker.md             # Skill auto : docker compose config + build
│   │   ├── stack-reset.md              # Commande manuelle : clean restart Docker
│   │   └── db-seed.md                  # Commande manuelle : insère des todos de test
│   └── hooks/                          # Scripts exécutés par les hooks settings.json
│       ├── check-secrets-bash.sh       # Bloque git add .env*, rm .gitignore
│       ├── check-secrets-write.sh      # Bloque écriture .env + secrets hardcodés
│       ├── check-secrets-edit.sh       # Bloque édition .env + injection secrets
│       └── run-specs-pre-edit.sh       # Lance les specs BDD avant chaque Write/Edit
├── .github/                            # GitHub configuration
│   ├── workflows/                      # CI/CD workflows
│   │   ├── ci.yml                      # CI principal : lint + tests API + tests web + commitlint
│   │   ├── setup.yml                   # Repository setup (branch protection, rebase-only)
│   │   └── dependabot-lockfile.yml     # Dependabot lockfile updates
│   ├── ISSUE_TEMPLATE/                 # Issue templates
│   ├── pull_request_template.md
│   ├── CODEOWNERS
│   ├── dependabot.yml
│   └── settings.yml
├── docs/                               # Documentation
│   ├── AGENTS.md                       # AI assistant guide
│   ├── PROJECT_STRUCTURE.md            # This file
│   ├── CONVENTIONS.md                  # Code conventions
│   ├── TECHNICAL_GUIDE.md              # Technical guide
│   ├── DESIGN_SYSTEM.md                # Tailwind UI design
│   ├── COMPONENT_REFERENCE.md          # API and UI components
│   ├── FEATURES.md                     # Epics and user stories
│   ├── SCREEN_FLOW.md                  # Web app screen flows
│   └── TASKS.md                        # Task tracking
├── .env.example                        # Environment variables template
├── .gitignore                          # Git ignore rules
├── .editorconfig                       # Editor settings (charset, indent, newline)
├── .mcp.json                           # Serveurs MCP (postgres, fetch, github)
├── commitlint.config.js                # Règles Conventional Commits
├── package.json                        # Config npm racine (commitlint)
├── pyproject.toml                      # Python project metadata
├── renovate.json                       # Renovate configuration
├── brief.md                            # Project specification (historical)
├── CLAUDE.md                           # AI assistant entry point
├── CONTRIBUTING.md                     # Contribution guidelines
├── CHANGELOG.md                        # Version history
├── LICENSE                             # MIT License
└── README.md                           # Main documentation
```

---

## Application Code

### API (`api/`)

| File | Purpose |
|------|---------|
| `main.py` | FastAPI app : routes, JSON logging, middleware HTTP, endpoint `/health`, routes auth/avatar/subtasks/deps |
| `database.py` | SQLAlchemy engine, session factory, `get_db` dependency |
| `models.py` | SQLAlchemy ORM models (`User`, `Todo` étendu, `TodoDependency`) |
| `schemas.py` | Pydantic models : todo, user, auth, dépendances |
| `crud.py` | CRUD todos, users, sous-tâches, dépendances, `_recalculate_progress` |
| `auth.py` | JWT (PyJWT) + bcrypt : hash, verify, create_token, dépendances FastAPI |
| `avatars/` | Fichiers avatar uploadés (créé automatiquement) |
| `pyproject.toml` | Python dependencies managed with `uv` (incl. bcrypt, PyJWT, pytest-bdd) |
| `tests/features/login_avatar.feature` | Specs Gherkin — feature login & avatar |
| `tests/features/subtasks_dependencies.feature` | Specs Gherkin — feature sous-tâches & dépendances |
| `tests/test_bdd_login_avatar.py` | Step definitions pytest-bdd feature 1 |
| `tests/test_bdd_subtasks.py` | Step definitions pytest-bdd feature 2 |

### Web (`web/`)

| File | Purpose |
|------|---------|
| `src/routes/+layout.svelte` | Root layout, imports `app.css` |
| `src/routes/+page.svelte` | Main page : state todos, auth, login panel, filtres |
| `src/lib/components/TodoItem.svelte` | Ligne todo : toggle, edit, delete, avatar, progress bar, bouton subtasks |
| `src/lib/components/LoginForm.svelte` | Formulaire login / register avec toggle |
| `src/lib/components/SubtaskList.svelte` | Liste sous-tâches inline avec ajout et toggle |
| `src/lib/api.ts` | Client fetch typé : auth, todos, subtasks, dépendances |
| `src/lib/auth.ts` | `persistToken`, `clearToken`, `loadPersistedToken` (localStorage) |
| `src/lib/types.ts` | Types TS : `Todo`, `User`, `TokenResponse`, `DependencyInfo`, etc. |
| `src/app.html` | HTML shell |
| `src/app.css` | Tailwind v4 entry point |
| `vite.config.ts` | Vite plugins (Tailwind, SvelteKit) and `/api` dev proxy |
| `svelte.config.js` | Adapter and preprocess configuration |
| `package.json` | Frontend dependencies and scripts (incl. @amiceli/vitest-cucumber) |
| `tests/features/login_avatar.feature` | Specs Gherkin frontend feature 1 |
| `tests/features/subtasks_dependencies.feature` | Specs Gherkin frontend feature 2 |
| `tests/steps/login_avatar.test.ts` | Step definitions vitest-cucumber feature 1 |
| `tests/steps/subtasks.test.ts` | Step definitions vitest-cucumber feature 2 |

---

## Configuration Files

### Project Configuration

| File | Purpose |
|------|---------|
| `package.json` | Bun dependencies (linting, commits), scripts |
| `pyproject.toml` | Python project metadata and tooling |
| `bun.lock` | Locked dependency versions |
| `.gitmoji.json` | Gitmoji-cli configuration |
| `.env.example` | Documents required environment variables |

### Code Quality

| File | Purpose |
|------|---------|
| `web/eslint.config.js` | ESLint 9 flat config — TypeScript + Svelte |
| `web/.prettierrc` | Prettier — formatage TypeScript et Svelte |
| `.editorconfig` | Paramètres éditeur universels (charset, indent, newline) |
| `commitlint.config.js` | Validation des messages de commit (Conventional Commits) |

### CI/CD

| File | Purpose |
|------|---------|
| `.github/workflows/ci.yml` | Lint + tests + couverture + commitlint à chaque PR |
| `renovate.json` | Mises à jour automatiques des dépendances |
| `.github/dependabot.yml` | Mises à jour de sécurité |

---

## Documentation (`docs/`)

| File | Purpose |
|------|---------|
| `AGENTS.md` | Main guide for AI assistants |
| `PROJECT_STRUCTURE.md` | This file - directory layout |
| `CONVENTIONS.md` | Code style, git and BDD conventions |
| `TECHNICAL_GUIDE.md` | Technical implementation guide |
| `DESIGN_SYSTEM.md` | Tailwind UI tokens and patterns |
| `COMPONENT_REFERENCE.md` | API endpoints and Svelte components |
| `FEATURES.md` | Epics and user stories |
| `SCREEN_FLOW.md` | Web app navigation flows |
| `TASKS.md` | Project task tracking |
| `PARTIE2_SKILLS_HOOKS_MCP.md` | Skills, commands, hooks, MCP servers |
| `PARTIE3_INFRASTRUCTURE.md` | 8 infrastructure pillars |
| `PARTIE4_BDD_SPEC_DRIVEN.md` | Spec Driven Development (BDD) |

---

*Last updated: 2026-06-25*
