## Why

L'application ne supporte actuellement qu'un usage solo : chaque todo est visible par tous mais n'appartient à personne. Les équipes ont besoin de partager des listes et d'assigner des tâches à des membres identifiés pour coordonner leur travail.

## What Changes

- Ajout d'un modèle `SharedList` permettant à un utilisateur propriétaire d'inviter d'autres comptes sur ses todos
- Deux niveaux de permission : `viewer` (lecture seule) et `editor` (création, édition, complétion)
- Système d'invitation par email : l'invité reçoit un lien, accepte et obtient l'accès
- L'assignation de todos (`assigned_to`) devient visible et utilisable par tous les membres ayant accès
- **BREAKING** : `GET /todos` ne retourne plus tous les todos du système — il retourne les todos de l'utilisateur connecté ET les todos des listes partagées avec lui
- Gestion des conflits : stratégie "last-write-wins" avec `updated_at` — pas de lock optimiste pour v1 (YAGNI)

## Capabilities

### New Capabilities

- `list-sharing`: Partager une liste de todos avec d'autres utilisateurs avec un niveau de permission (viewer/editor)
- `member-invitations`: Inviter un utilisateur par email, gérer l'acceptation et la révocation d'accès
- `collaborative-todos`: Voir et interagir avec les todos des listes partagées selon ses permissions

### Modified Capabilities

- `todo-visibility`: Le scope de `GET /todos` change — filtré par appartenance et partage, plus global

## Impact

- **API** : nouveaux endpoints `/lists`, `/lists/{id}/members`, `/invitations`
- **Modèles** : nouveaux modèles `TodoList`, `ListMember` ; `Todo` reçoit une FK `list_id`
- **Auth** : tous les endpoints todos nécessitent désormais une authentification (breaking pour les todos publics)
- **Frontend** : UI de partage sur la liste, indicateur de permission, panneau membres
- **Dépendances** : aucune nouvelle dépendance externe requise
