---
description: "Task list — Système de rappels sur les todos"
---

# Tasks: Système de rappels sur les todos

**Input**: Design documents from `specs/001-todo-reminders/`
**Prerequisites**: plan.md ✅ spec.md ✅ research.md ✅ data-model.md ✅ contracts/api.md ✅

---

## Phase 1 : Setup (Infrastructure partagée)

**Purpose**: Ajouter la dépendance manquante et préparer la structure.

- [ ] T001 Ajouter `python-dateutil>=2.9.0` aux dépendances dans `api/pyproject.toml` et synchroniser avec `uv sync`
- [ ] T002 [P] Ajouter le type `DeadlineStatus` (`'normal' | 'urgent' | 'overdue'`) et les champs `deadline` et `recurrence` à l'interface `Todo` dans `web/src/lib/types.ts`

---

## Phase 2 : Fondation (Prérequis bloquants)

**Purpose**: Étendre le modèle de données et les schémas avant toute user story.

**⚠️ CRITIQUE** : Aucune user story ne peut démarrer avant cette phase.

- [ ] T003 Ajouter les colonnes `deadline = Column(DateTime(timezone=True), nullable=True)` et `recurrence = Column(String(10), nullable=False, default='none')` au modèle `Todo` dans `api/models.py`
- [ ] T004 [P] Ajouter les champs `deadline: datetime | None` et `recurrence: Literal['none','daily','weekly','monthly']` aux schémas `TodoCreate`, `TodoUpdate` et `TodoResponse` dans `api/schemas.py` — avec validation Pydantic : `recurrence != 'none'` requiert `deadline` non null (validator `@model_validator`)
- [ ] T005 [P] Ajouter `deadline` et `recurrence` aux mappings de `crud.create_todo` et `crud.update_todo` dans `api/crud.py`
- [ ] T006 Ajouter la logique d'effet de bord dans `crud.update_todo` : quand `completed=True` ET `recurrence != 'none'` ET `deadline` non null, créer un nouveau todo avec la prochaine deadline calculée via `python-dateutil.relativedelta` dans `api/crud.py`
- [ ] T007 [P] Exposer `deadline` et `recurrence` dans `_todo_response` dans `api/main.py`
- [ ] T008 Faire un `stack-reset` pour recréer la DB PostgreSQL avec les nouvelles colonnes : `docker compose down -v && docker compose up --build -d`

**Checkpoint** : `GET /todos` retourne `deadline` et `recurrence` dans chaque todo.

---

## Phase 3 : User Story 1 — Deadline et statut visuel (P1) 🎯 MVP

**Goal**: Un utilisateur peut configurer une deadline sur un todo et voir son statut visuel (urgent/overdue) dans la liste.

**Independent Test**: Créer un todo avec deadline passée via l'UI → badge rouge "En retard" visible dans la liste sans rechargement.

### Tests — User Story 1

> **RED d'abord** : écrire ces tests AVANT l'implémentation frontend, vérifier qu'ils échouent.

- [ ] T009 [P] [US1] Écrire les tests API pour deadline dans `api/tests/test_api.py` :
  - `test_create_todo_with_deadline` — vérifie que `deadline` est retourné dans la réponse
  - `test_update_todo_deadline` — vérifie la mise à jour de deadline
  - `test_create_todo_recurrence_without_deadline_returns_422` — vérifie la validation Pydantic
- [ ] T010 [P] [US1] Écrire les tests CRUD pour deadline dans `api/tests/test_crud.py` :
  - `test_create_todo_with_deadline_and_recurrence`
  - `test_update_todo_sets_deadline`

### Implémentation — User Story 1

- [ ] T011 [P] [US1] Créer le composant `DeadlineBadge.svelte` dans `web/src/lib/components/DeadlineBadge.svelte` : reçoit une prop `deadline: string | null`, calcule le statut (`getDeadlineStatus`), affiche badge rouge "En retard" / orange "Urgent" / rien si normal
- [ ] T012 [US1] Intégrer `DeadlineBadge` dans `web/src/lib/components/TodoItem.svelte` : afficher le badge sous le titre du todo, visible en mode lecture et en mode édition
- [ ] T013 [US1] Ajouter les champs deadline (date-time input) dans le formulaire d'édition de `web/src/lib/components/TodoItem.svelte` : input `datetime-local`, bouton "Supprimer la deadline" si deadline existante
- [ ] T014 [US1] Ajouter les champs deadline dans le formulaire de création (`web/src/routes/+page.svelte`) : input optionnel `datetime-local`

**Checkpoint** : US1 indépendamment testable — créer un todo avec deadline passée → badge rouge visible.

---

## Phase 4 : User Story 2 — Récurrence (P2)

**Goal**: Configurer une récurrence sur un todo récurrent. Quand il est complété, une nouvelle occurrence apparaît automatiquement.

**Independent Test**: Créer un todo avec deadline et recurrence "weekly", le compléter → un nouveau todo identique apparaît avec deadline +7 jours.

### Tests — User Story 2

- [ ] T015 [P] [US2] Écrire les tests CRUD pour l'effet de bord récurrence dans `api/tests/test_crud.py` :
  - `test_complete_daily_todo_creates_next_occurrence`
  - `test_complete_weekly_todo_creates_next_occurrence`
  - `test_complete_monthly_todo_creates_next_occurrence`
  - `test_complete_todo_without_recurrence_no_duplicate`
- [ ] T016 [P] [US2] Écrire le test API `test_complete_recurring_todo_creates_new_todo` dans `api/tests/test_api.py`

### Implémentation — User Story 2

- [ ] T017 [US2] Ajouter le sélecteur de récurrence dans le formulaire d'édition de `web/src/lib/components/TodoItem.svelte` : `<select>` avec options none/daily/weekly/monthly, désactivé si pas de deadline
- [ ] T018 [US2] Ajouter le sélecteur de récurrence dans le formulaire de création (`web/src/routes/+page.svelte`)
- [ ] T019 [US2] Mettre à jour `web/src/lib/types.ts` : ajouter `recurrence` dans `TodoCreate` et `TodoUpdate`

**Checkpoint** : US2 testable — todo "weekly" complété → nouveau todo dans la liste avec deadline +7j.

---

## Phase 5 : User Story 3 — Vue d'ensemble urgences (P3)

**Goal**: Identifier en un coup d'œil todos urgents et en retard dans toute la liste.

**Independent Test**: Liste avec 3 todos (deadline passée, deadline dans 12h, deadline dans 48h) → couleurs et badges distincts sans ouvrir aucun todo.

### Tests — User Story 3

- [ ] T020 [P] [US3] Écrire un test vitest pour `getDeadlineStatus` dans `web/tests/deadline.test.ts` :
  - `test_overdue_returns_overdue`
  - `test_urgent_within_24h`
  - `test_normal_beyond_24h`
  - `test_no_deadline_returns_normal`

### Implémentation — User Story 3

- [ ] T021 [US3] Extraire la fonction `getDeadlineStatus(deadline: string | null)` dans `web/src/lib/utils/deadline.ts` (réutilisée par `DeadlineBadge` et les tests)
- [ ] T022 [P] [US3] Ajouter une bordure colorée sur le `<li>` de `web/src/lib/components/TodoItem.svelte` selon le statut : rouge (overdue), orange (urgent), gris (normal)
- [ ] T023 [US3] Vérifier que les badges restent visibles avec les filtres "actif" et "complété" actifs (aucune modification de code attendue, test visuel)

**Checkpoint** : US3 testable — liste avec 3 todos de deadlines différentes → couleurs distinctes immédiatement visibles.

---

## Phase 6 : Polish & Qualité

- [ ] T024 [P] Écrire le fichier BDD `api/tests/features/reminders.feature` avec les scénarios Gherkin des 3 user stories
- [ ] T025 [P] Écrire les step definitions BDD dans `api/tests/test_bdd_reminders.py`
- [ ] T026 Vérifier couverture API : `uv run pytest --cov=. --cov-fail-under=80` — ajuster tests si < 80%
- [ ] T027 [P] Vérifier lint API : `uv run ruff check .`
- [ ] T028 [P] Vérifier lint + types frontend : `npm run check && npm run lint`
- [ ] T029 Valider le quickstart manuellement (`specs/001-todo-reminders/quickstart.md`) avec le Docker running

---

## Dépendances & Ordre d'exécution

### Dépendances entre phases

- **Phase 1** : aucune dépendance — démarrer immédiatement
- **Phase 2** : dépend de Phase 1 — BLOQUE toutes les user stories
- **Phase 3 (US1)** : dépend de Phase 2 — MVP livrable
- **Phase 4 (US2)** : dépend de Phase 2 (T006 doit exister) — peut démarrer en parallèle de US1
- **Phase 5 (US3)** : dépend de T011 (DeadlineBadge) — démarrer après T011
- **Phase 6** : dépend de toutes les user stories

### Dans chaque user story

- Tests (T009-T010, T015-T016, T020) : écrire et vérifier qu'ils **échouent** avant implémentation
- Modèles/schémas avant services avant endpoints
- Backend avant frontend (contrat API stable requis)

### Opportunités parallèles

- T001 ‖ T002 (setup indépendants)
- T003 → T004 ‖ T005 (schémas et CRUD après modèle)
- T009 ‖ T010 (tests API et CRUD indépendants)
- T011 ‖ T012 peuvent être préparés pendant que T009/T010 s'écrivent
- T015 ‖ T016 indépendants

---

## Stratégie d'implémentation

### MVP First (User Story 1 uniquement)

1. Phases 1 + 2 (setup + fondation)
2. Phase 3 (US1 : deadline + badge visuel)
3. **STOP et VALIDER** : tester US1 indépendamment
4. Demo possible dès ce point

### Livraison incrémentale

1. Setup + Fondation → base stable
2. US1 → MVP (deadline visible) → demo
3. US2 → récurrence → demo
4. US3 → vue d'ensemble → demo final

---

## Notes

- `[P]` = parallélisable (fichiers différents, pas de dépendances non résolues)
- `[USn]` = appartient à la user story n (traçabilité spec ↔ tâche)
- Les tests doivent **échouer** avant l'implémentation (RED du cycle TDD)
- Committer après chaque phase ou groupe logique
- S'arrêter à chaque checkpoint pour valider indépendamment
