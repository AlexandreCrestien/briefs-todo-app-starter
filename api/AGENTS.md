# AGENTS.md — API

Context for AI assistants working in the `api/` directory.

## Stack

- **FastAPI** + **Uvicorn** (ASGI)
- **SQLAlchemy 2** ORM — SQLite locally, PostgreSQL in Docker
- **Pydantic v2** for request/response validation
- **uv** for dependency management (not pip, not poetry)

## Commands

```bash
# From api/
uv sync                            # Install / sync dependencies from uv.lock
uv run uvicorn main:app --reload   # Dev server at http://localhost:8000
uv run pytest                      # All tests
uv run pytest tests/test_api.py    # Single file
uv run pytest -k "test_create"     # Single test by name pattern
uv run ruff check .                # Lint
uv run ruff format .               # Format
```

## File responsibilities

| File | Purpose |
|------|---------|
| `main.py` | App init, route definitions, `create_all` on startup |
| `database.py` | Engine, `SessionLocal`, `get_db` dependency |
| `models.py` | SQLAlchemy ORM (`Todo` table) |
| `schemas.py` | Pydantic: `TodoCreate`, `TodoUpdate`, `TodoResponse` |
| `crud.py` | Pure DB helpers — no FastAPI imports |
| `tests/conftest.py` | In-memory SQLite fixtures (`db_session`, `client`) |

## Database

- **Local dev**: `sqlite:///./todo.db` (default when `DATABASE_URL` is unset)
- **Docker / prod**: PostgreSQL via `DATABASE_URL=postgresql://...`
- Schema is created automatically at startup (`Base.metadata.create_all`)
- **Tests** always use an in-memory SQLite database — no live DB needed

## Dependency pattern

Routes use `db: Session = Depends(get_db)` and delegate all DB work to `crud.py`.
Never import FastAPI in `crud.py` — keep it testable in isolation.

## Adding a new endpoint

1. Add CRUD helper in `crud.py` (typed, no HTTP concerns)
2. Add Pydantic schema in `schemas.py` if needed
3. Add route in `main.py` using `Depends(get_db)`
4. Add tests in `tests/test_api.py` using the `client` fixture

## Constraints

- Python >= 3.12
- All functions must have type hints
- `TodoUpdate` fields are all optional (partial update pattern)
- `TodoResponse` must set `model_config = {"from_attributes": True}` for ORM serialization
