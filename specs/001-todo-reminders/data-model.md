# Data Model: Système de rappels

**Feature**: 001-todo-reminders
**Date**: 2026-06-26

## Entities modifiées

### Todo (extension)

Deux colonnes ajoutées au modèle `Todo` existant (`api/models.py`) :

| Champ | Type SQL | Nullable | Défaut | Contrainte |
|---|---|---|---|---|
| `deadline` | `TIMESTAMP WITH TIME ZONE` | Oui | NULL | — |
| `recurrence` | `VARCHAR(10)` | Non | `'none'` | `IN ('none','daily','weekly','monthly')` |

**Règle métier** : `recurrence != 'none'` n'est valide que si `deadline IS NOT NULL`. Validé par Pydantic côté API.

---

## Schémas Pydantic (extensions)

### `TodoCreate` (extension)

```
+ deadline: datetime | None = None
+ recurrence: Literal['none','daily','weekly','monthly'] = 'none'
```

### `TodoUpdate` (extension)

```
+ deadline: datetime | None = None          # None = supprimer la deadline
+ recurrence: Literal['none','daily','weekly','monthly'] | None = None
```

### `TodoResponse` (extension)

```
+ deadline: datetime | None = None
+ recurrence: str = 'none'
```

---

## Entité calculée (non stockée)

### `DeadlineStatus`

Valeur calculée côté client à partir de `Todo.deadline` et `Date.now()`.

| Valeur | Condition |
|---|---|
| `'normal'` | `deadline` is null OU `deadline` > maintenant + 24h |
| `'urgent'` | `deadline` dans les 24 prochaines heures |
| `'overdue'` | `deadline` < maintenant |

**Calcul TypeScript** :
```
function getDeadlineStatus(deadline: string | null): 'normal' | 'urgent' | 'overdue' {
  if (!deadline) return 'normal'
  const diff = new Date(deadline).getTime() - Date.now()
  if (diff < 0) return 'overdue'
  if (diff < 24 * 60 * 60 * 1000) return 'urgent'
  return 'normal'
}
```

---

## Logique CRUD impactée

### `crud.update_todo` — effet de bord récurrence

Après la mise à jour standard, si `completed=True` AND `db_todo.recurrence != 'none'` AND `db_todo.deadline IS NOT NULL` :

1. Calculer `next_deadline` :
   - `daily` → `deadline + 1 day`
   - `weekly` → `deadline + 7 days`
   - `monthly` → `deadline + relativedelta(months=1)` (dateutil)
2. Créer un nouveau `Todo` avec :
   - Mêmes `title`, `description`, `assigned_to`, `recurrence`
   - `deadline = next_deadline`
   - `completed = False`
   - `parent_id = None` (todo racine)
3. Commit dans la même transaction.

**Dépendance** : `python-dateutil` pour `relativedelta` (calcul mensuel correct : 31 jan + 1 mois = 28/29 fév selon l'année).
