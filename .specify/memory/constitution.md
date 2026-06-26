<!--
Sync Impact Report
==================
Version change: (template) → 1.0.0
Modified principles: N/A (initial ratification)
Added sections: Core Principles, Quality Gates, Development Workflow, Governance
Removed sections: N/A
Templates updated:
  ✅ plan-template.md — Constitution Check gates reflect principles below
  ✅ spec-template.md — no structural change required
  ✅ tasks-template.md — no structural change required
Deferred TODOs: none
-->

# Todo App Constitution

## Core Principles

### I. Spec-First (NON-NEGOTIABLE)

Every new feature MUST have a written spec (spec.md) before any implementation begins.
Specs are committed to the repo under `specs/[###-feature-name]/` and serve as the
source of truth for implementation, review, and regression. No PR is merged without
a corresponding spec or spec update.

### II. API-Contract Driven

The FastAPI backend is the authoritative source of the data contract. Frontend types
(`web/src/lib/types.ts`) and the API client (`web/src/lib/api.ts`) MUST be derived
from and consistent with the API's actual response schemas. Manual divergence between
backend schemas (Pydantic) and frontend types is a defect.

### III. Test-First (NON-NEGOTIABLE)

Tests are written before implementation code for every new feature or bug fix.
The Red-Green-Refactor cycle is enforced:
- Write failing test(s) covering the acceptance scenarios in the spec.
- Confirm they fail.
- Implement minimal code to make them pass.
- Refactor while keeping tests green.
API coverage MUST remain ≥ 80% (enforced by `pytest-cov --cov-fail-under=80`).

### IV. Simplicity & YAGNI

No abstraction, helper, or infrastructure is introduced unless a concrete immediate
need exists. Three similar lines are preferred over a premature abstraction. Feature
flags, backwards-compatibility shims, and dead code MUST NOT be committed.
Complexity requires documented justification in the plan.

### V. Observability

Every API endpoint emits structured JSON logs (python-json-logger) for request
method, path, status, and duration. The `GET /health` endpoint MUST remain functional
and check DB connectivity. Silent failures are prohibited — errors are logged with
context before propagating.

## Quality Gates

Before any implementation task is marked complete, ALL of the following MUST pass:

- `uv run ruff check .` — zero lint errors (API)
- `uv run pytest --cov=. --cov-fail-under=80` — tests green, coverage ≥ 80% (API)
- `npm run check` — Svelte + TypeScript type-check (frontend)
- `npm run lint` — ESLint zero errors (frontend)
- `npm run test` — vitest green (frontend)

Docker build (`docker compose build`) MUST succeed before marking a feature done.

## Development Workflow

1. Write or update `specs/[###-feature-name]/spec.md` (via `/speckit-specify`)
2. Generate implementation plan (`/speckit-plan`)
3. Generate task list (`/speckit-tasks`)
4. Write failing tests for acceptance scenarios
5. Implement task by task, running quality gates after each task
6. All gates green → mark feature complete

**Stack**: SvelteKit (Svelte 5 runes only — no legacy `$:`) → FastAPI → PostgreSQL.
**Commits**: Conventional Commits format (`feat`, `fix`, `refactor`, `test`, `docs`…).
**Git**: Rebase-only. Branch from `develop`. Never commit directly to `main`/`develop`.

## Governance

This constitution supersedes all other development practices in this repository.
Amendments require:
1. A documented rationale (added as a comment in this file).
2. Increment of `CONSTITUTION_VERSION` following semantic versioning rules.
3. Update of any affected templates under `.specify/templates/`.

All PRs are reviewed against this constitution. Violations block merge.

**Version**: 1.0.0 | **Ratified**: 2026-06-26 | **Last Amended**: 2026-06-26
