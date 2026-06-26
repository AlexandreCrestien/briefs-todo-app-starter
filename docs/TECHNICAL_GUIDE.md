# Technical Guide

Detailed guide for technical implementation aspects.

## Tech Stack

| Category | Technology | Version |
|----------|------------|---------|
| API Framework | FastAPI | >= 0.115.0 |
| ASGI Server | Uvicorn | >= 0.34.0 |
| ORM | SQLAlchemy | >= 2.0.0 |
| Validation | Pydantic | >= 2.0.0 |
| Logging | python-json-logger | >= 4.1.0 |
| Database | SQLite (built-in) / PostgreSQL (optional) | - / 16 |
| Frontend | SvelteKit (Svelte 5 runes) | ^2.15 (svelte ^5.16) |
| Styling | Tailwind CSS | ^4.0 |
| Bundler | Vite | ^6.0 |
| Language (frontend) | TypeScript | ^5.7 |
| Linter (frontend) | ESLint 9 (flat config) | ^9.0 |
| Formatter | Prettier | ^3.0 |
| Python | CPython | >= 3.12 |
| Node | Node.js | >= 22 |
| Package Manager | npm (root + web/) | >= 10 |
| Commit Lint | commitlint | ^19.0 |
| CI | GitHub Actions | — |

---

## Architecture

```text
┌────────────────────┐        ┌─────────────────────┐        ┌────────────┐
│  SvelteKit (Vite)  │  ───▶  │   FastAPI (uvicorn) │  ───▶  │  Database  │
│   localhost:5173   │        │    localhost:8000   │        │  (SQLite)  │
└────────────────────┘        └─────────────────────┘        └────────────┘
       (browser)              (proxied via /api in dev)        (todo.db)
```

The Vite dev server proxies `/api/*` requests to the FastAPI service, so the API needs no CORS
configuration during development. In production, serve the SvelteKit build behind the same origin
as the API (reverse proxy) or enable CORS on the FastAPI app.

---

## Docker Compose

The project ships a production-grade `docker-compose.yml` with three services on two isolated
networks:

```text
┌─────────────────── frontend network ─────────────────────┐
│                                                           │
│  web (Nginx :8080)  ──/api/──▶  api (:8000)              │
│                                  │                        │
└──────────────────────────────────┼────────────────────────┘
                    ┌── backend network ──┐
                    │  db (Postgres :5432) │
                    └──────────────────────┘
```

- **`db`**: PostgreSQL 16-alpine, credentials from `.env`, data in named volume `pgdata`,
  health-checked before the API starts.
- **`api`**: Built from `api/Dockerfile`, receives `DATABASE_URL` from `.env`.
- **`web`**: Built from `web/Dockerfile` (static SvelteKit build served by Nginx). Nginx proxies
  `/api/` to `http://api:8000/`.

`docker-compose.override.yml` extends the base config for local dev: exposes PostgreSQL on
`localhost:5432` and configure `develop.watch` pour le hot reload (voir section Dev Environment).

### Environment setup

```bash
cp .env.example .env   # Fill POSTGRES_USER / POSTGRES_PASSWORD / POSTGRES_DB / DATABASE_URL
docker compose up --build
```

---

## FastAPI Application

### Database Connection (`database.py`)

```python
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./todo.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### Models (`models.py`)

Trois modèles SQLAlchemy :

```python
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(254), unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    avatar_path = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Todo(Base):
    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(String(500), nullable=True)
    completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    # Partie 4 — sous-tâches / assignation / progression
    parent_id = Column(Integer, ForeignKey("todos.id"), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    progress = Column(Integer, default=0, nullable=False)


class TodoDependency(Base):
    __tablename__ = "todo_dependencies"
    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id"),)

    id = Column(Integer, primary_key=True, index=True)
    blocker_id = Column(Integer, ForeignKey("todos.id", ondelete="CASCADE"), nullable=False)
    blocked_id = Column(Integer, ForeignKey("todos.id", ondelete="CASCADE"), nullable=False)
```

### Schemas (`schemas.py`)

```python
# Auth / users
class UserCreate(BaseModel):
    email: EmailStr
    pwd: str = Field(..., alias="password")

class UserResponse(BaseModel):
    id: int
    email: str
    avatar_url: str | None = None
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Todos (étendus)
class TodoCreate(TodoBase):
    parent_id: int | None = None
    assigned_to: int | None = None

class TodoResponse(TodoBase):
    id: int
    created_at: datetime
    updated_at: datetime | None = None
    parent_id: int | None = None
    assigned_to: int | None = None
    progress: int = 0
    assigned_user: UserResponse | None = None

# Dépendances
class DependencyCreate(BaseModel):
    blocker_id: int

class DependencyResponse(BaseModel):
    id: int
    blocker_id: int
    blocked_id: int
```

### Authentification (`auth.py`)

Module dédié à la gestion JWT et bcrypt, sans dépendances FastAPI directes (sauf `Depends`).

| Fonction | Rôle |
|----------|------|
| `hash_password(plain)` | bcrypt hash |
| `verify_password(plain, hashed)` | bcrypt verify |
| `create_access_token(user_id)` | JWT HS256, expire 24h |
| `get_current_user_id(token)` | Décode le JWT → `int \| None` |
| `require_current_user_id(token)` | Dépendance FastAPI, lève 401 si absent |

La clé de signature est lue depuis `JWT_SIGNING_KEY` (variable d'env). Un fallback dev est
fourni pour les tests locaux — **ne jamais utiliser en production sans override**.

Stockage des avatars : `api/avatars/` (configurable via `AVATAR_DIR`).

### Logging (`main.py`)

Au démarrage, `main.py` configure le logging Python pour émettre du JSON structuré vers stdout.
Chaque requête HTTP est loguée par un middleware avec `method`, `path`, `status` et `duration_ms`.

```python
from pythonjsonlogger import jsonlogger

def _setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
```

### Health check (`GET /health`)

Endpoint de santé utilisé par le healthcheck Docker et les outils de monitoring externes.
Pinge la base de données (`SELECT 1`) et retourne 200 ou 503 si la DB est indisponible.

```python
@app.get("/health", tags=["monitoring"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "database": "ok"}
```

### Endpoints (`main.py`)

| Method | Path | Auth | Status | Description |
|--------|------|------|--------|-------------|
| GET | `/health` | — | 200 / 503 | Health check |
| POST | `/auth/register` | — | 201 / 409 | Inscription |
| POST | `/auth/login` | — | 200 / 401 | Login → JWT |
| POST | `/auth/logout` | — | 200 | Logout stateless |
| GET | `/users/me` | ✓ | 200 / 401 | Profil courant |
| POST | `/users/me/avatar` | ✓ | 200 | Upload avatar (multipart) |
| GET | `/users/{id}/avatar` | — | 200 / 404 | Téléchargement avatar |
| GET | `/todos` | — | 200 | Liste todos racines |
| GET | `/todos/{id}` | — | 200 / 404 | Un todo |
| POST | `/todos` | — | 201 / 422 | Créer todo |
| PUT | `/todos/{id}` | — | 200 / 404 | Modifier todo |
| DELETE | `/todos/{id}` | — | 204 / 404 | Supprimer todo |
| GET | `/todos/{id}/subtasks` | — | 200 / 404 | Sous-tâches |
| POST | `/todos/{id}/subtasks` | — | 201 / 404 | Créer sous-tâche |
| GET | `/todos/{id}/dependencies` | — | 200 / 404 | Bloquants/bloqués |
| POST | `/todos/{id}/dependencies` | — | 201 / 404 | Ajouter bloquant |
| DELETE | `/todos/dependencies/{dep_id}` | — | 204 / 404 | Supprimer dépendance |

La documentation Swagger interactive est disponible sur `http://localhost:8000/docs`.

---

## SvelteKit Frontend

### Vite Configuration (`vite.config.ts`)

The Vite dev server proxies `/api/*` to the FastAPI service, removing the need for CORS in
development.

```ts
import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [tailwindcss(), sveltekit()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      }
    }
  }
});
```

### Tailwind v4 Entry (`src/app.css`)

Tailwind v4 is loaded with a single CSS-first import. No `tailwind.config.js` is required for the
default token set.

```css
@import 'tailwindcss';
```

### Typed Fetch Client (`src/lib/api.ts`)

Le client gère automatiquement le token JWT via un module-level `_token` :

```ts
let _token: string | null = null;
export function setToken(t: string | null) { _token = t; }
export function getToken(): string | null { return _token; }

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json', ...init?.headers };
  if (_token) headers['Authorization'] = `Bearer ${_token}`;
  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  // Auth
  register: (payload: UserCreate) => request<User>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload: UserCreate) => request<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),
  getMe: () => request<User>('/users/me'),
  uploadAvatar: (file: File) => { /* FormData + requestForm */ },

  // Todos
  listTodos: () => request<Todo[]>('/todos'),
  createTodo: (payload: TodoCreate) => request<Todo>('/todos', { method: 'POST', body: JSON.stringify(payload) }),
  updateTodo: (id: number, payload: TodoUpdate) => request<Todo>(`/todos/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteTodo: (id: number) => request<void>(`/todos/${id}`, { method: 'DELETE' }),

  // Subtasks
  listSubtasks: (parentId: number) => request<Todo[]>(`/todos/${parentId}/subtasks`),
  createSubtask: (parentId: number, payload: TodoCreate) => request<Todo>(`/todos/${parentId}/subtasks`, { method: 'POST', body: JSON.stringify(payload) }),

  // Dependencies
  getDependencies: (todoId: number) => request<DependencyInfo>(`/todos/${todoId}/dependencies`),
  addDependency: (todoId: number, payload: DependencyCreate) => request<DependencyResponse>(`/todos/${todoId}/dependencies`, { method: 'POST', body: JSON.stringify(payload) }),
  removeDependency: (depId: number) => request<void>(`/todos/dependencies/${depId}`, { method: 'DELETE' }),
};
```

Le token est persisté dans `localStorage` via `src/lib/auth.ts` (`persistToken`, `clearToken`,
`loadPersistedToken`) et restauré au montage de la page via `$effect`.

### Reactive State (Svelte 5 runes)

The main page uses runes for reactive state and derived values:

```svelte
<script lang="ts">
  import { api } from '$lib/api';

  let todos = $state<Todo[]>([]);
  let filter = $state<'all' | 'active' | 'completed'>('all');

  const visibleTodos = $derived.by(() => {
    if (filter === 'active') return todos.filter((t) => !t.completed);
    if (filter === 'completed') return todos.filter((t) => t.completed);
    return todos;
  });

  $effect(() => {
    api.listTodos().then((list) => (todos = list));
  });
</script>
```

---

## Dev Environment — docker compose watch

En développement Docker, `docker compose watch` (Compose 2.22+) synchronise les fichiers sans
redémarrer les conteneurs :

```bash
docker compose watch
```

Comportements configurés dans `docker-compose.override.yml` :

| Service | Action | Déclencheur |
|---------|--------|-------------|
| `api` | `sync` → uvicorn `--reload` prend le relais | Modification de `./api/*.py` |
| `api` | `rebuild` | Modification de `pyproject.toml` ou `uv.lock` |
| `web` | `rebuild` | Modification de `web/src/` ou `web/package.json` |

---

## CI/CD

Le workflow `.github/workflows/ci.yml` s'exécute sur chaque push et PR vers `main` et `develop`.

### Jobs

| Job | Ce qu'il fait |
|-----|---------------|
| `api-lint-test` | Ruff + pytest avec couverture (seuil 80%) |
| `web-lint-test` | svelte-check + ESLint + vitest |
| `commit-lint` | Valide les messages de commit de la PR (Conventional Commits) |

### Commitlint

Les commits doivent suivre le format Conventional Commits :

```
<type>(<scope>): <description>
```

Types autorisés : `feat` `fix` `docs` `style` `refactor` `perf` `test` `chore` `ci` `build` `revert`

Exemples valides :
- `feat(api): add pagination to /todos`
- `fix(web): prevent double submit on form`
- `ci: add coverage threshold to pytest job`

---

## Development Workflow

### Feature Development

```bash
git checkout develop
git pull origin develop
git checkout -b feature/description

# Option A — Docker (recommandé, tout inclus)
docker compose watch

# Option B — local sans Docker
# Terminal 1 — API
cd api && uv run uvicorn main:app --reload
# Terminal 2 — Frontend
cd web && npm run dev

git push origin feature/description
# Ouvrir une PR vers develop
```

### Pre-commit Checklist

- [ ] `cd api && uv run ruff check .` passe
- [ ] `cd api && uv run pytest` passe (couverture ≥ 80%)
- [ ] `cd api && uv run pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py` — specs BDD passent
- [ ] `cd web && npm run check` passe (TypeScript + svelte-check)
- [ ] `cd web && npm run lint` passe (ESLint)
- [ ] `cd web && npm run format:check` passe (Prettier)
- [ ] `cd web && npm run test` — specs BDD vitest passent
- [ ] Message de commit respecte le format Conventional Commits
- [ ] `GET /health` répond 200 si Docker tourne
- [ ] Aucun secret dans les fichiers stagés

---

*Last updated: 2026-06-25*
