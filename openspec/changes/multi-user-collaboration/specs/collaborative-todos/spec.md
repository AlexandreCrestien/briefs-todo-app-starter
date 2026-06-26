## ADDED Requirements

### Requirement: Editor can create todos in a shared list
Un membre avec rôle `editor` SHALL pouvoir créer des todos dans une liste partagée dont il est membre.

#### Scenario: Editor creates a todo in a shared list
- **WHEN** un `editor` envoie `POST /todos` avec `list_id` d'une liste partagée
- **THEN** le todo est créé avec `list_id` renseigné et `assigned_to` null (par défaut)
- **THEN** tous les membres de la liste voient ce todo dans leur `GET /todos`

#### Scenario: Viewer cannot create todos in a shared list
- **WHEN** un `viewer` envoie `POST /todos` avec `list_id` d'une liste où il est `viewer`
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Editor can edit todos in a shared list
Un membre avec rôle `editor` SHALL pouvoir modifier (titre, description, complétion) les todos d'une liste partagée dont il est membre, y compris les todos créés par d'autres membres.

#### Scenario: Editor updates a todo created by another member
- **WHEN** un `editor` envoie `PUT /todos/{id}` pour un todo appartenant à la liste partagée
- **THEN** la modification est enregistrée (last-write-wins sur `updated_at`)
- **THEN** la réponse 200 retourne le todo mis à jour

#### Scenario: Viewer cannot edit todos
- **WHEN** un `viewer` envoie `PUT /todos/{id}` pour un todo de la liste partagée
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Members see each other's assigned user info
Tous les membres d'une liste partagée SHALL voir le champ `assigned_user` (email + avatar) sur les todos assignés à un membre de la liste.

#### Scenario: Assigned user info is visible to all members
- **WHEN** n'importe quel membre (viewer ou editor) envoie `GET /todos`
- **THEN** les todos avec `assigned_to` renseigné incluent `assigned_user.email` et `assigned_user.avatar_url`

---

### Requirement: Editor can assign todos to list members
Un `editor` SHALL pouvoir assigner un todo à n'importe quel membre de la liste via `assigned_to`.

#### Scenario: Editor assigns a todo to another member
- **WHEN** un `editor` envoie `PUT /todos/{id}` avec `assigned_to` égal à l'`id` d'un membre de la liste
- **THEN** le todo est mis à jour avec `assigned_to` renseigné
- **THEN** la réponse 200 inclut `assigned_user` avec les infos du membre assigné

#### Scenario: Cannot assign to user not in the list
- **WHEN** un `editor` envoie `PUT /todos/{id}` avec `assigned_to` d'un utilisateur non-membre de la liste
- **THEN** la réponse est 422 Unprocessable Entity

---

### Requirement: Editor can delete todos in a shared list
Un membre `editor` SHALL pouvoir supprimer des todos dans la liste partagée. Le propriétaire peut supprimer n'importe quel todo de ses listes.

#### Scenario: Editor deletes a todo from shared list
- **WHEN** un `editor` envoie `DELETE /todos/{id}` pour un todo de la liste
- **THEN** le todo est supprimé
- **THEN** la réponse est 204 No Content
- **THEN** le todo n'apparaît plus dans `GET /todos` d'aucun membre

#### Scenario: Viewer cannot delete todos
- **WHEN** un `viewer` envoie `DELETE /todos/{id}` pour un todo de la liste partagée
- **THEN** la réponse est 403 Forbidden
