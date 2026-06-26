# check-api

Validate the API after modifying Python files: lint with Ruff, then run the test suite.

## TRIGGER

Auto-invoke this skill whenever you have finished modifying one or more Python files inside `api/`
(excluding test files themselves when only tests changed). Run it before reporting the task as done.

## Steps

1. From the `api/` directory, run Ruff lint:

   ```bash
   cd api && uv run ruff check .
   ```

2. Run the full test suite (uses in-memory SQLite — no live DB required):

   ```bash
   cd api && uv run pytest -q
   ```

3. If either command fails, fix the errors before marking the task complete.

## Notes

- All tests are isolated via the `db_session` / `client` fixtures in `tests/conftest.py`.
- Never skip a failing test — fix it or raise it with the user.
- If `uv sync` has not been run yet, run it first to install dependencies.
