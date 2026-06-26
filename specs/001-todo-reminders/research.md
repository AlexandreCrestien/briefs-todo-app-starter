# Research: Système de rappels

**Feature**: 001-todo-reminders
**Date**: 2026-06-26

## Decision 1 — Format de stockage de la deadline

**Decision**: Colonne `deadline` de type `DateTime(timezone=True)` nullable sur le modèle `Todo` existant.

**Rationale**: Cohérent avec `created_at` et `updated_at` déjà en place dans `models.py`. PostgreSQL stocke en UTC, la conversion vers la timezone navigateur se fait côté client. Aucune bibliothèque supplémentaire requise.

**Alternatives considered**:
- Stocker en Unix timestamp (Integer) → moins lisible en DB, pas de valeur ajoutée
- Stocker en String ISO 8601 → perd le typage natif SQL, plus difficile à interroger

---

## Decision 2 — Enum de récurrence

**Decision**: Colonne `recurrence` de type `String(10)` sur `Todo`, valeurs autorisées : `none`, `daily`, `weekly`, `monthly`. Valeur par défaut : `none`.

**Rationale**: SQLAlchemy `Enum` natif ou `String` constrainted. `String` choisi pour éviter une migration ALTER TYPE en PostgreSQL si l'enum s'étend. La validation est gérée par Pydantic (`Literal`).

**Alternatives considered**:
- `SQLAlchemy.Enum` Python → requiert `ALTER TYPE` PostgreSQL pour ajouter des valeurs
- Integer (0/1/2/3) → perd la lisibilité en DB directe

---

## Decision 3 — Calcul de l'état deadline (normal/urgent/overdue)

**Decision**: Calculé côté **client** (TypeScript) au moment du rendu, non stocké en base.

**Rationale**: L'état dépend de l'heure courante → toute valeur stockée serait immédiatement stale. Le calcul est O(1) par todo, négligeable. Utilise la timezone du navigateur (comportement attendu per la spec). Pas de polling/websocket nécessaire pour v1.

**Alternatives considered**:
- Colonne calculée en DB via trigger → couplée à l'heure serveur (timezone fixe), complexité inutile
- Endpoint dédié `GET /todos/{id}/status` → round-trip réseau inutile pour une valeur calculable localement

---

## Decision 4 — Création automatique du todo récurrent

**Decision**: Déclenchée dans `crud.update_todo` quand `completed=True` ET `db_todo.recurrence != 'none'`. La nouvelle deadline = deadline originale + période. Le nouveau todo est créé dans la même transaction.

**Rationale**: Même pattern architectural que `_recalculate_progress` existant dans `crud.py` — effet de bord géré dans le CRUD après la mise à jour principale. Pas de scheduler externe (YAGNI pour v1). Atomique (même transaction DB).

**Deadline recalcul**: depuis la deadline originale (pas la date de complétion) pour éviter la dérive temporelle. Ex: deadline le 1er, complété le 3 → prochaine deadline le 8 (pas le 10).

**Alternatives considered**:
- Celery / APScheduler → over-engineering pour v1, ajoute une dépendance infrastructure lourde
- Webhook/event bus → même constat
- Déclenchement côté frontend → non atomique, peut échouer silencieusement

---

## Decision 5 — Seuil "urgent"

**Decision**: < 24 heures avant la deadline.

**Rationale**: Standard industrie pour les outils de gestion de tâches (Todoist, Asana). Documenté dans la spec et suffisamment clair pour les tests.

**Alternatives considered**:
- Configurable par utilisateur → complexité hors scope v1
- < 1 heure → trop court pour agir
