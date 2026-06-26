# db-seed

Seed the database with a set of sample todos for manual testing and UI development.

## When to use

Use this command when:
- Starting fresh after a `stack-reset` and needing representative data
- Testing filter tabs (needs a mix of completed/active todos)
- Demonstrating the app to stakeholders

## Prerequisites

The API must be running. Check with:

```bash
curl -s http://localhost:8000/todos
```

If it fails, start the stack first: `docker compose up -d` or `uv run uvicorn main:app --reload`.

## Steps

Create a set of todos via the API covering different states:

```bash
# Active todos
curl -s -X POST http://localhost:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title": "Set up development environment", "description": "Install uv, Node, Docker", "completed": false}'

curl -s -X POST http://localhost:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title": "Read project documentation", "description": "Start with CLAUDE.md and docs/AGENTS.md", "completed": false}'

curl -s -X POST http://localhost:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title": "Write API tests", "description": "Cover all CRUD endpoints", "completed": false}'

# Completed todos
curl -s -X POST http://localhost:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title": "Initialize Git repository", "completed": true}'

curl -s -X POST http://localhost:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title": "Configure Docker Compose", "description": "db + api + web with network isolation", "completed": true}'
```

Confirm the seed worked:

```bash
curl -s http://localhost:8000/todos | python3 -m json.tool
```

Alternatively, use the MCP postgres tool to verify directly:

```sql
SELECT id, title, completed FROM todos ORDER BY id;
```
