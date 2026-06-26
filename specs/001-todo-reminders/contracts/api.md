# API Contracts: Système de rappels

**Feature**: 001-todo-reminders
**Date**: 2026-06-26

## Endpoints modifiés

### `POST /todos` — Créer un todo avec deadline/récurrence

**Nouveaux champs dans le body** :

```json
{
  "title": "Rapport hebdomadaire",
  "description": "Optionnel",
  "deadline": "2026-07-04T18:00:00Z",
  "recurrence": "weekly"
}
```

**Règle de validation** : `recurrence != "none"` requiert que `deadline` soit fourni → HTTP 422 sinon.

**Response 201** :

```json
{
  "id": 42,
  "title": "Rapport hebdomadaire",
  "description": "Optionnel",
  "completed": false,
  "deadline": "2026-07-04T18:00:00Z",
  "recurrence": "weekly",
  "progress": 0,
  "parent_id": null,
  "assigned_to": null,
  "assigned_user": null,
  "created_at": "2026-06-26T10:00:00Z",
  "updated_at": null
}
```

---

### `PUT /todos/{todo_id}` — Mettre à jour deadline/récurrence

**Nouveaux champs acceptés** :

```json
{
  "deadline": "2026-07-04T18:00:00Z",
  "recurrence": "weekly"
}
```

**Supprimer la deadline** : envoyer `"deadline": null` → deadline supprimée, recurrence remise à `"none"` automatiquement.

**Effet de bord — todo récurrent complété** :

Quand `completed: true` est envoyé sur un todo avec `recurrence != "none"` :

- Response 200 : le todo mis à jour (complété)
- Effet de bord : un nouveau todo est créé en base (non retourné dans cette réponse)
- Le nouveau todo apparaît au prochain `GET /todos`

**Response 200** : même structure que POST /todos response ci-dessus.

---

### `GET /todos` — Liste avec deadline/récurrence

**Champs ajoutés dans chaque todo de la liste** :

```json
[
  {
    "id": 1,
    "title": "...",
    "deadline": "2026-06-26T17:00:00Z",
    "recurrence": "daily",
    ...
  }
]
```

`deadline` peut être `null` pour les todos sans deadline.

---

## Validation errors (HTTP 422)

| Cas | Message |
|---|---|
| `recurrence != "none"` sans `deadline` | `"recurrence requires a deadline to be set"` |
| `recurrence` valeur invalide | `"recurrence must be one of: none, daily, weekly, monthly"` |
| `deadline` format invalide | Géré par Pydantic (`datetime` parsing) |
