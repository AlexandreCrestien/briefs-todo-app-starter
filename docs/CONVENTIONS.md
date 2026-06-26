# Conventions

Advanced coding conventions and guidelines.

## Code Style

### General Principles

- Write readable, self-documenting code
- Follow the DRY principle (Don't Repeat Yourself)
- Keep functions small and focused
- Use meaningful names for variables and functions

### Python Conventions (PEP 8)

| Element | Convention | Example |
|---------|------------|---------|
| Modules | snake_case | `database.py` |
| Classes | PascalCase | `TodoResponse` |
| Functions | snake_case | `get_todo_by_id` |
| Constants | UPPER_SNAKE_CASE | `MAX_TITLE_LENGTH` |
| Variables | snake_case | `todo_item` |
| Private | leading underscore | `_validate_input` |

### File Naming

| Context | Convention | Example |
|---------|------------|---------|
| Python modules | snake_case | `crud.py`, `database.py` |
| Config files | kebab-case | `docker-compose.yml` |
| Dockerfiles | PascalCase + dot | `Dockerfile.api` |
| Documentation | UPPER_SNAKE_CASE | `TECHNICAL_GUIDE.md` |

### Python File Organization

```python
# 1. Standard library imports
import os
from datetime import datetime

# 2. Third-party imports
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

# 3. Local imports
from database import get_db
from models import Todo
from schemas import TodoCreate

# 4. Constants
MAX_TITLE_LENGTH = 200

# 5. Functions / Classes
def create_todo(db: Session, todo: TodoCreate) -> Todo:
    """Create a new todo item."""
    ...
```

---

## Type Hints

All Python code must use type hints:

```python
# Function signatures
def get_todo(db: Session, todo_id: int) -> Todo | None:
    ...

# Variable annotations (when not obvious)
todos: list[Todo] = []

# Pydantic models
class TodoCreate(BaseModel):
    title: str
    description: str | None = None
    completed: bool = False
```

---

## Code Formatting

### Python

Ruff gère à la fois le lint et le formatage Python :

```bash
cd api && uv run ruff check .   # lint
cd api && uv run ruff format .  # formatage (facultatif, ruff check --fix couvre l'essentiel)
```

### TypeScript / Svelte

Prettier formate tout le frontend. ESLint détecte les erreurs logiques.

```bash
cd web && npm run lint          # ESLint — erreurs logiques
cd web && npm run format        # Prettier — formatage (écriture)
cd web && npm run format:check  # Prettier — vérification seule (CI)
```

Config : `web/.prettierrc` (singleQuote, semi, tabWidth 2) + `web/eslint.config.js` (flat config ESLint 9).

---

## Python Package Management

The API uses **`uv`** (not pip, not poetry). All dependency commands run through uv:

```bash
uv sync              # Install deps from uv.lock
uv add <package>     # Add a runtime dependency
uv add --dev <pkg>   # Add a dev dependency
uv run <command>     # Run a command in the venv (pytest, ruff, uvicorn)
```

Dependencies are declared in `api/pyproject.toml` and locked in `api/uv.lock`. Both files are
committed to Git.

---

## Docker Conventions

### Dockerfile Best Practices

- Use specific base image tags (e.g., `python:3.12-slim`, not `python:latest`)
- Group `RUN` commands to minimize layers
- Copy dependency files before application code (layer caching)
- Create and use non-root users
- Use `.dockerignore` to exclude unnecessary files
- Clean pip cache: `pip install --no-cache-dir`

### Docker Compose

- Use environment variable substitution from `.env`
- Define explicit networks for service isolation
- Set resource limits (`deploy.resources.limits`)
- Configure restart policies (`restart: unless-stopped`)
- Use named volumes for persistent data

---

## Testing Conventions

### Test File Naming

- Unit tests: `test_*.py`
- Integration tests: `test_*_integration.py`
- BDD step definitions: `test_bdd_*.py` (Python) / `*.test.ts` in `tests/steps/` (TypeScript)
- Gherkin feature files: `tests/features/*.feature`

### Test Structure (unit/integration)

```python
class TestTodoCrud:
    """Tests for todo CRUD operations."""

    def test_create_todo_with_valid_data(self, db_session):
        # Arrange
        todo_data = TodoCreate(title="Test task")

        # Act
        result = create_todo(db_session, todo_data)

        # Assert
        assert result.title == "Test task"
        assert result.completed is False

    def test_create_todo_without_title_fails(self, db_session):
        # Arrange / Act / Assert
        with pytest.raises(ValidationError):
            TodoCreate(title="")
```

### BDD — pytest-bdd (Python)

Les scénarios Gherkin dans `api/tests/features/` sont liés à pytest via la macro `scenarios()`
au sommet de chaque fichier de step definitions. La fixture `context` (dict mutable) transporte
l'état entre les steps Given/When/Then d'un même scénario.

```python
# Lier le fichier .feature
scenarios("features/login_avatar.feature")

# Partager l'état entre steps
@given(parsers.parse('a registered user with email "{email}"'))
def registered_user(client, context, email):
    context["email"] = email
    r = client.post("/auth/register", json={"email": email, "password": "Passw0rd!"})
    context["user"] = r.json()

@when("the user logs in with correct credentials")
def login(client, context):
    context["response"] = client.post("/auth/login",
        json={"email": context["email"], "password": "Passw0rd!"})

@then(parsers.parse("the login succeeds with status {code:d}"))
def check_status(context, code):
    assert context["response"].status_code == code
```

### BDD — @amiceli/vitest-cucumber (TypeScript)

Les specs Gherkin dans `web/tests/features/` sont chargées via `loadFeature`. Chaque
`Given`/`When`/`Then` tourne comme un `it()` vitest distinct.

**Règle critique :** `afterEach(() => vi.unstubAllGlobals())` s'exécute entre chaque step.
Placer `vi.stubGlobal('fetch', ...)` dans le step **`When`** (pas `Given`) pour que le mock
soit actif au moment de l'appel réseau.

```ts
Scenario('Login returns an access token', ({ Given, When, Then }) => {
  let result: TokenResponse;

  Given('setup', () => { /* intentionally empty — mock set in When */ });

  When('the api logs in', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(SAMPLE_TOKEN)))  // ← ici
    result = await api.login({ email: 'test@example.com', password: 'pass' });
  });

  Then('the result contains a token', () => {
    expect(typeof result.access_token).toBe('string');
  });
});
```

**Note de compatibilité :** utiliser `@amiceli/vitest-cucumber@3.x` avec vitest 2.x.
Les versions 6.x+ exigent vitest ≥ 4.

---

## Git Conventions

### Branch Strategy

This project uses a **rebase-only** merge strategy (`develop` -> `main`).

```text
main     --A--B-------------------------------> (production)
                \
develop          C--D--E-----------------------> (integration)
                          \
feature/xxx                F--G----------------> (feature branches)
```

**Golden rules:**

1. **Never commit directly to `main`** - only via PR from `develop`
2. **Never commit directly to `develop`** - always via feature/fix branch
3. **Never `git merge main` into `develop`** - use `git rebase origin/main`
4. **Always rebase your branch on `develop`** before opening a PR

### Branch Naming

```text
feature/short-description
fix/issue-number-description
refactor/component-name
docs/update-readme
hotfix/issue-description
```

### Commit Messages (Conventional Commits)

Le projet utilise le format **Conventional Commits**, validé automatiquement par commitlint en CI.

```
<type>(<scope>): <description>
```

Types autorisés :

| Type | Quand l'utiliser |
|------|-----------------|
| `feat` | Nouvelle fonctionnalité |
| `fix` | Correction de bug |
| `docs` | Documentation uniquement |
| `style` | Formatage, espaces (pas de logique) |
| `refactor` | Refactoring sans changement de comportement |
| `perf` | Amélioration de performance |
| `test` | Ajout ou correction de tests |
| `chore` | Maintenance, dépendances |
| `ci` | Modification des workflows CI |
| `build` | Système de build, Docker |
| `revert` | Annulation d'un commit précédent |

Exemples valides :

```
feat(api): add pagination to GET /todos
fix(web): prevent double submit on create form
ci: add ESLint job to CI workflow
build(docker): switch api to multi-stage Dockerfile
docs: update pre-commit checklist
```

La validation est faite par `commitlint.config.js` à la racine. En CI, tous les commits de la PR
sont vérifiés par le job `commit-lint`.

---

## Documentation

### Code Comments

```python
# Single line comment for brief explanations

# Multi-line comment for complex logic
# explaining the why, not the what

def public_function(param: str) -> None:
    """Docstring for public functions.

    Args:
        param: Description of the parameter.

    Returns:
        Description of the return value.
    """
    ...
```

### Markdown Style

- Follow markdownlint rules
- No trailing whitespace
- Single blank line between sections
- Use fenced code blocks with language identifier

---

*Last updated: 2026-06-25*
