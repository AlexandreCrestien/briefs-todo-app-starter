## MODIFIED Requirements

### Requirement: GET /todos returns todos scoped to current user
`GET /todos` SHALL retourner uniquement les todos auxquels l'utilisateur authentifié a accès : ses propres todos (sans `list_id` ou avec `list_id` dont il est propriétaire) ET les todos des listes où il est membre (`ListMember`). Les todos d'autres utilisateurs sans liste partagée ne sont pas visibles.

**Comportement précédent** : `GET /todos` retournait tous les todos du système sans filtre d'appartenance.

**Nouveau comportement** : filtré par `(todos.list_id IS NULL AND todos créés par current_user) OR (todos.list_id IN listes où current_user est membre ou propriétaire)`.

#### Scenario: User sees only their own todos (no shared lists)
- **WHEN** un utilisateur authentifié sans liste partagée envoie `GET /todos`
- **THEN** la réponse contient uniquement les todos qu'il a créés
- **THEN** les todos d'autres utilisateurs ne sont pas inclus

#### Scenario: User sees todos from shared lists
- **WHEN** un utilisateur est membre d'une liste partagée et envoie `GET /todos`
- **THEN** la réponse inclut les todos de cette liste (créés par lui ou d'autres membres)
- **THEN** le champ `list_id` est renseigné sur ces todos

#### Scenario: GET /todos requires authentication
- **WHEN** un client non authentifié envoie `GET /todos`
- **THEN** la réponse est 401 Unauthorized

#### Scenario: Revoked member loses visibility
- **WHEN** un membre est révoqué d'une liste (ListMember supprimé)
- **THEN** au prochain `GET /todos`, les todos de cette liste ne sont plus retournés

#### Scenario: Todos without list_id are private by default
- **WHEN** un utilisateur crée un todo sans `list_id`
- **THEN** ce todo n'est visible que par lui-même dans `GET /todos`
- **THEN** aucun autre utilisateur ne le voit, même s'ils sont membres d'autres listes partagées ensemble
