# Implementation Plan: Système de rappels sur les todos

**Branch**: `001-todo-reminders` | **Date**: 2026-06-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-todo-reminders/spec.md`

## Summary

Ajouter une deadline (date/heure) et une récurrence (daily/weekly/monthly) sur les todos.
L'état de deadline (normal/urgent/overdue) est calculé côté client. Quand un todo récurrent
est complété, une nouvelle occurrence est créée automatiquement dans la même transaction.
Canal de notification : in-app uniquement (indicateurs visuels dans la liste).

## Technical Context

**Language/Version**: Python 3.12 (API) + TypeScript 5.7 / Svelte 5 (frontend)

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Pydantic v2, python-dateutil (nouveau),
SvelteKit 2, Tailwind 4

**Storage**: PostgreSQL (Docker) — colonnes `deadline TIMESTAMPTZ` et `recurrence VARCHAR(10)`
ajoutées à la table `todos`

**Testing**: pytest + pytest-bdd (API, coverage ≥ 80%), vitest + @amiceli/vitest-cucumber
(frontend)

**Target Platform**: Linux server (Docker) + navigateur moderne

**Project Type**: Web application full-stack (backend API + frontend SPA)

**Performance Goals**: Standard — rendu de la liste < 300ms, calcul du statut deadline O(n)
côté client

**Constraints**: Coverage API ≥ 80%, Svelte 5 runes uniquement (pas de `$:`),
Conventional Commits

**Scale/Scope**: Fonctionnalité individuelle sur todos existants, pas de scheduler externe

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Statut | Vérification |
|---|---|---|
| I. Spec-First | ✅ PASS | `specs/001-todo-reminders/spec.md` existe et est validé |
| II. API-Contract Driven | ✅ PASS | Contracts définis dans `contracts/api.md` |
| III. Test-First | ✅ PASS | Tests écrits AVANT implémentation (tâches T010-T013 en premier) |
| IV. Simplicity/YAGNI | ✅ PASS | 2 colonnes DB, pas de scheduler, calcul client-side |
| V. Observability | ✅ PASS | Logging existant couvre les nouveaux endpoints sans modification |

**Aucune violation** — pas de Complexity Tracking requis.

## Project Structure

### Documentation (this feature)

```text
specs/001-todo-reminders/
├── plan.md              ← ce fichier
├── research.md          ← Phase 0 (décisions de design)
├── data-model.md        ← Phase 1 (modèle de données)
├── quickstart.md        ← Phase 1 (validation manuelle)
├── contracts/
│   └── api.md           ← Phase 1 (contrats API)
├── checklists/
│   └── requirements.md  ← checklist spec (tous ✅)
└── tasks.md             ← Phase 2 (/speckit-tasks — à générer)
```

### Source Code

```text
api/
├── models.py            ← +deadline, +recurrence sur Todo
├── schemas.py           ← +deadline, +recurrence sur TodoCreate/Update/Response
├── crud.py              ← +effet de bord récurrence dans update_todo
├── main.py              ← validation recurrence+deadline dans create_todo/update_todo
└── tests/
    ├── test_api.py      ← +tests deadline/recurrence (endpoints)
    ├── test_crud.py     ← +tests effet de bord récurrence
    └── features/
        └── reminders.feature  ← BDD specs (Gherkin)

web/src/lib/
├── types.ts             ← +deadline, +recurrence, +DeadlineStatus
├── api.ts               ← pas de modification (champs passés via payload existant)
└── components/
    ├── TodoItem.svelte  ← +badge deadline (urgent/overdue), +champs deadline/recurrence en édition
    └── DeadlineBadge.svelte  ← nouveau composant badge
```

## Complexity Tracking

> Aucune violation — section vide.
