## ADDED Requirements

### Requirement: User can create a todo list
Un utilisateur authentifié SHALL pouvoir créer une `TodoList` nommée. La liste est créée avec lui comme propriétaire (`owner`). Un utilisateur peut posséder plusieurs listes.

#### Scenario: Successful list creation
- **WHEN** un utilisateur authentifié envoie `POST /lists` avec un `name` valide
- **THEN** la liste est créée avec `owner_id` égal à l'utilisateur courant
- **THEN** la réponse 201 contient `id`, `name`, `owner_id`, `created_at`

#### Scenario: List creation requires authentication
- **WHEN** un client non authentifié envoie `POST /lists`
- **THEN** la réponse est 401 Unauthorized

#### Scenario: List name cannot be empty
- **WHEN** un utilisateur authentifié envoie `POST /lists` avec `name` vide ou absent
- **THEN** la réponse est 422 Unprocessable Entity

---

### Requirement: Owner can add todos to a list
Un propriétaire ou un membre `editor` SHALL pouvoir rattacher un todo existant à une liste via `list_id`. Un todo ne peut appartenir qu'à une seule liste à la fois.

#### Scenario: Create todo in a list
- **WHEN** un utilisateur authentifié envoie `POST /todos` avec un `list_id` valide dont il est membre `editor` ou propriétaire
- **THEN** le todo est créé avec `list_id` renseigné
- **THEN** la réponse 201 contient `list_id`

#### Scenario: Cannot assign todo to list without membership
- **WHEN** un utilisateur authentifié envoie `POST /todos` avec un `list_id` d'une liste dont il n'est pas membre
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Owner can view their lists
Un utilisateur authentifié SHALL pouvoir lister toutes les listes dont il est propriétaire ou membre.

#### Scenario: GET /lists returns owned and shared lists
- **WHEN** un utilisateur authentifié envoie `GET /lists`
- **THEN** la réponse contient les listes dont il est propriétaire ET les listes où il est `ListMember`
- **THEN** chaque liste inclut `id`, `name`, `owner_id`, `member_count`, `role` (rôle de l'utilisateur courant)

#### Scenario: Lists from other users not in response
- **WHEN** un utilisateur authentifié envoie `GET /lists`
- **THEN** les listes auxquelles il n'appartient pas n'apparaissent pas dans la réponse

---

### Requirement: Owner can delete their list
Le propriétaire d'une liste SHALL pouvoir la supprimer. Les todos de la liste voient leur `list_id` mis à `null` (orphelins) — ils ne sont pas supprimés.

#### Scenario: Owner deletes their list
- **WHEN** le propriétaire envoie `DELETE /lists/{id}`
- **THEN** la réponse est 204 No Content
- **THEN** les todos ayant ce `list_id` ont désormais `list_id = null`
- **THEN** les membres de la liste n'ont plus accès aux todos précédemment partagés

#### Scenario: Non-owner cannot delete list
- **WHEN** un membre non-propriétaire envoie `DELETE /lists/{id}`
- **THEN** la réponse est 403 Forbidden
