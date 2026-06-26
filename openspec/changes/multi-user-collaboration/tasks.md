## 1. Setup & Fondation DB

- [ ] 1.1 Ajouter le modèle `TodoList(id, name, owner_id FK users, created_at)` dans `api/models.py`
- [ ] 1.2 Ajouter le modèle `ListMember(id, list_id FK todo_lists, user_id FK users, role VARCHAR(10))` avec contrainte UNIQUE `(list_id, user_id)` dans `api/models.py`
- [ ] 1.3 Ajouter le modèle `ListInvitation(id, list_id FK, invitee_email, token UUID, role, status VARCHAR(10), expires_at, created_at)` dans `api/models.py`
- [ ] 1.4 Ajouter la colonne `list_id = Column(Integer, ForeignKey("todo_lists.id"), nullable=True)` au modèle `Todo` dans `api/models.py`
- [ ] 1.5 Faire un `stack-reset` : `docker compose down -v && docker compose up --build -d` pour recréer la DB avec les nouveaux modèles

## 2. Schemas Pydantic

- [ ] 2.1 Créer `TodoListCreate(name: str)`, `TodoListResponse(id, name, owner_id, member_count, role, created_at)` dans `api/schemas.py`
- [ ] 2.2 Créer `ListMemberResponse(id, list_id, user_id, role, user: UserResponse)` dans `api/schemas.py`
- [ ] 2.3 Créer `InvitationCreate(email: EmailStr, role: Literal['viewer','editor'])`, `InvitationResponse(id, invitation_token, invitee_email, role, status, expires_at)` dans `api/schemas.py`
- [ ] 2.4 Ajouter `list_id: int | None = None` à `TodoCreate` et `list_id: int | None` à `TodoResponse` dans `api/schemas.py`

## 3. CRUD — Listes & Membres

- [ ] 3.1 Créer `crud.create_list(db, name, owner_id)` retournant `TodoList` dans `api/crud.py`
- [ ] 3.2 Créer `crud.get_lists_for_user(db, user_id)` retournant listes possédées + listes où `user_id` est `ListMember` dans `api/crud.py`
- [ ] 3.3 Créer `crud.delete_list(db, list_id, owner_id)` — vérifie propriété, met `todos.list_id = null` en cascade, supprime `ListMember` et `ListInvitation` dans `api/crud.py`
- [ ] 3.4 Créer `crud.add_member(db, list_id, user_id, role)` dans `api/crud.py`
- [ ] 3.5 Créer `crud.remove_member(db, list_id, user_id)` dans `api/crud.py`
- [ ] 3.6 Créer `crud.get_user_role_in_list(db, list_id, user_id)` retournant `'owner' | 'editor' | 'viewer' | None` dans `api/crud.py`

## 4. CRUD — Invitations

- [ ] 4.1 Créer `crud.create_invitation(db, list_id, invitee_email, role)` — génère UUID token, expire dans 7 jours dans `api/crud.py`
- [ ] 4.2 Créer `crud.accept_invitation(db, token, current_user_id)` — valide token (non expiré, non utilisé, email correspond), crée `ListMember`, met status `accepted` dans `api/crud.py`
- [ ] 4.3 Créer `crud.get_invitation_by_token(db, token)` dans `api/crud.py`

## 5. CRUD — Todos avec filtre de visibilité

- [ ] 5.1 Modifier `crud.get_todos(db, user_id)` pour filtrer : `(list_id IS NULL AND created_by = user_id) OR (list_id IN listes où user_id est owner ou ListMember)` dans `api/crud.py`

  > Note : `Todo` n'a pas de `created_by` FK. Pour les todos sans `list_id`, utiliser `assigned_to = user_id OR id IN (todos créés via token user_id)`. Alternative simple pour v1 : tous les todos sans `list_id` sont visibles uniquement si `assigned_to = user_id` — ou ajouter `created_by` au modèle. Choisir l'approche la plus simple et la documenter.

- [ ] 5.2 Modifier `crud.create_todo` pour valider que `list_id` appartient à une liste dont l'utilisateur est `owner` ou `editor` dans `api/crud.py`
- [ ] 5.3 Modifier `crud.update_todo` pour vérifier que l'utilisateur a le droit `editor` ou `owner` sur le todo (via `list_id`) avant toute modification dans `api/crud.py`
- [ ] 5.4 Modifier `crud.delete_todo` pour vérifier les droits (`owner` ou `editor`) avant suppression dans `api/crud.py`

## 6. Endpoints FastAPI — Listes

- [ ] 6.1 Ajouter `POST /lists` (auth required) → appelle `crud.create_list`, retourne 201 + `TodoListResponse` dans `api/main.py`
- [ ] 6.2 Ajouter `GET /lists` (auth required) → appelle `crud.get_lists_for_user`, retourne 200 + liste dans `api/main.py`
- [ ] 6.3 Ajouter `DELETE /lists/{list_id}` (auth required, owner only) → appelle `crud.delete_list`, retourne 204 dans `api/main.py`

## 7. Endpoints FastAPI — Membres & Invitations

- [ ] 7.1 Ajouter `POST /lists/{list_id}/invitations` (auth required, owner only) → appelle `crud.create_invitation`, retourne 201 + `InvitationResponse` dans `api/main.py`
- [ ] 7.2 Ajouter `POST /invitations/{token}/accept` (auth required) → appelle `crud.accept_invitation`, retourne 200 + `{list_id, role, list_name}` dans `api/main.py`
- [ ] 7.3 Ajouter `GET /lists/{list_id}/members` (auth required, any member) → retourne liste de `ListMemberResponse` dans `api/main.py`
- [ ] 7.4 Ajouter `DELETE /lists/{list_id}/members/{user_id}` (auth required, owner only) → appelle `crud.remove_member`, retourne 204 dans `api/main.py`
- [ ] 7.5 Ajouter `DELETE /lists/{list_id}/members/me` (auth required) → appelle `crud.remove_member` avec `current_user.id`, retourne 204 dans `api/main.py`

## 8. Endpoints FastAPI — Auth obligatoire sur todos

- [ ] 8.1 Modifier `GET /todos` pour requérir `current_user` (Depends auth) et appeler `crud.get_todos(db, user_id=current_user.id)` dans `api/main.py`
- [ ] 8.2 Ajouter `list_id` dans la réponse de `_todo_response()` dans `api/main.py`

## 9. Tests API

- [ ] 9.1 Écrire `test_create_list` et `test_get_lists` dans `api/tests/test_api.py`
- [ ] 9.2 Écrire `test_create_invitation` et `test_accept_invitation` dans `api/tests/test_api.py`
- [ ] 9.3 Écrire `test_todo_visibility_scoped_to_user` — vérifie que GET /todos ne retourne pas les todos d'autres users dans `api/tests/test_api.py`
- [ ] 9.4 Écrire `test_editor_can_edit_shared_todo` et `test_viewer_cannot_edit` dans `api/tests/test_api.py`
- [ ] 9.5 Écrire `test_revoked_member_loses_visibility` dans `api/tests/test_api.py`
- [ ] 9.6 Vérifier couverture : `uv run pytest --cov=. --cov-fail-under=80`

## 10. Frontend — Types & API client

- [ ] 10.1 Ajouter `TodoList`, `ListMember`, `ListInvitation` à `web/src/lib/types.ts` ; ajouter `list_id?: number | null` à `Todo` et `TodoCreate`
- [ ] 10.2 Ajouter `getLists()`, `createList(name)`, `deleteList(id)` dans `web/src/lib/api.ts`
- [ ] 10.3 Ajouter `inviteMember(listId, email, role)`, `acceptInvitation(token)`, `removeMember(listId, userId)` dans `web/src/lib/api.ts`
- [ ] 10.4 Ajouter `getListMembers(listId)` dans `web/src/lib/api.ts`

## 11. Frontend — UI Partage

- [ ] 11.1 Créer `web/src/lib/components/ListPanel.svelte` : liste des listes de l'utilisateur, bouton "Nouvelle liste", bouton "Gérer les membres" par liste
- [ ] 11.2 Créer `web/src/lib/components/InviteModal.svelte` : formulaire email + rôle, appelle `inviteMember`, affiche le token d'invitation généré
- [ ] 11.3 Créer `web/src/lib/components/MemberList.svelte` : liste des membres d'une liste avec leur rôle, bouton "Révoquer" pour le propriétaire
- [ ] 11.4 Modifier `web/src/routes/+page.svelte` : afficher `ListPanel` à gauche, filtrer les todos affichés par liste sélectionnée, passer `list_id` à la création de todo
- [ ] 11.5 Modifier `web/src/lib/components/TodoItem.svelte` : afficher l'indicateur de liste (`list_id`) et le badge de permission (`viewer`/`editor`) sur les todos partagés

## 12. Frontend — Tests & Qualité

- [ ] 12.1 Écrire tests vitest pour `ListPanel` dans `web/tests/list-panel.test.ts` : mock `getLists`, vérifie rendu
- [ ] 12.2 Vérifier types : `npm run check` dans `web/`
- [ ] 12.3 Vérifier lint : `npm run lint` dans `web/`
- [ ] 12.4 Vérifier lint Python : `uv run ruff check .` dans `api/`
