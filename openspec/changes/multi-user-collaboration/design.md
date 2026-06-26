## Context

L'application est une todo-list full-stack (FastAPI + SvelteKit) avec auth JWT. Chaque todo appartient au système global — il n'y a pas de notion de "liste" ni d'espace de travail partagé. `assigned_to` existe mais n'est qu'un champ FK optionnel sans contrôle d'accès.

L'objectif est d'introduire des listes partagées sans casser l'expérience solo existante : un utilisateur sans liste partagée doit continuer à utiliser l'app exactement comme avant.

Contraintes clés :
- PostgreSQL en production, SQLite en dev local — pas de migration Alembic, `create_all` au démarrage
- Coverage API ≥ 80% maintenu
- Svelte 5 runes uniquement (pas de `$:`)
- Conventional Commits enforced par commitlint

## Goals / Non-Goals

**Goals:**
- Un utilisateur peut créer une `TodoList` et y rattacher ses todos
- Il peut inviter d'autres comptes (par email) avec permission `viewer` ou `editor`
- `GET /todos` retourne les todos de l'utilisateur + ceux des listes partagées avec lui
- Un `editor` peut créer, éditer et compléter des todos dans la liste partagée
- Un `viewer` peut uniquement lire les todos de la liste

**Non-Goals:**
- Notifications email réelles (invitation = lien interne, pas d'envoi SMTP)
- Gestion de conflits optimiste (lock pessimiste, CRDT) — last-write-wins suffit pour v1
- Transfert de propriété d'une liste
- Listes publiques (accès sans auth)
- Granularité de permission par todo (niveau liste uniquement)

## Decisions

### D1 — Modèle `TodoList` séparé (vs. champ `group_id` sur Todo)

**Choix** : nouveau modèle `TodoList` avec `owner_id` FK vers `users`.

**Pourquoi** : une liste est une entité de premier ordre avec ses propres membres et permissions. Mettre `group_id` sur `Todo` obligerait à répliquer la logique de permission à chaque opération todo. Un modèle dédié isole clairement les responsabilités.

**Alternative écartée** : colonne `shared_with` JSON sur `Todo` — non extensible, pas queryable proprement.

### D2 — Table `ListMember` pour les permissions

**Choix** : table de jointure `list_members(list_id, user_id, role)` avec `role` en `VARCHAR(10)` (`viewer`/`editor`).

**Pourquoi** : permet d'ajouter des rôles futurs sans toucher au modèle, et de requêter efficacement "quelles listes l'utilisateur X peut-il voir ?"

**Alternative écartée** : JSONB `permissions` sur `TodoList` — pas queryable par index.

### D3 — Invitations en table `ListInvitation` (pas d'envoi email)

**Choix** : table `list_invitations(list_id, invitee_email, token, role, status, expires_at)`. Le token est un UUID retourné dans la réponse API — le propriétaire le partage manuellement.

**Pourquoi** : pas de dépendance SMTP. Compatible avec le principe YAGNI. L'email peut être ajouté dans une v2 sans changer le modèle.

**Alternative écartée** : invitation directe sans token (accept par email uniquement) — nécessiterait SMTP.

### D4 — `Todo.list_id` nullable (opt-in)

**Choix** : `list_id = Column(Integer, ForeignKey("todo_lists.id"), nullable=True)`.

**Pourquoi** : les todos existants continuent de fonctionner sans liste. Un todo sans `list_id` appartient uniquement à son créateur (`assigned_to` ou créateur implicite).

**Impact BREAKING** : `GET /todos` filtre désormais par propriétaire + membres — les todos sans `list_id` ne sont visibles que par leur créateur.

### D5 — Stratégie d'accès : middleware de permission dans les routes

**Choix** : dependency FastAPI `get_list_access(list_id, required_role)` injectée dans les routes qui manipulent des todos de liste.

**Pourquoi** : cohérent avec le pattern auth existant (`get_current_user`). Centralisé, testable unitairement.

**Alternative écartée** : vérification inline dans chaque route — duplication + oublis.

### D6 — Authentification obligatoire sur tous les endpoints todos

**Choix** : `GET /todos` et toutes les mutations requièrent désormais un token JWT.

**Pourquoi** : le scope de `GET /todos` change — retourner des todos partagés privés sans auth serait une faille. Les todos publics (sans auth) n'ont jamais été documentés comme une feature.

**BREAKING** : clients actuels sans token reçoivent 401. Documenté dans la migration.

## Risks / Trade-offs

**[R1] `create_all` ne migre pas les colonnes existantes** → Mitigation : `/project:stack-reset` requis après deploy (perte des données dev). En prod, prévoir Alembic avant d'activer cette feature.

**[R2] Filtrage `GET /todos` plus lent** (JOIN sur `list_members`) → Mitigation : index sur `list_members(user_id)` et `todos(list_id)`. Standard pour ce volume.

**[R3] Tokens d'invitation exposés dans les réponses API** → Mitigation : expiration 7 jours, usage unique (status `accepted`/`expired`). Pas stockés en clair dans les logs (structured logging existant filtre les tokens).

**[R4] Last-write-wins sur édition simultanée** → Mitigation : accepté pour v1. Le champ `updated_at` permet de détecter le problème post-hoc. YAGNI : < 5 utilisateurs par liste en usage typique.

**[R5] Todos existants deviennent invisibles pour les non-propriétaires** → C'est le comportement voulu (privacy by default). BREAKING documenté.

## Migration Plan

1. **Développement** : `docker compose down -v && docker compose up --build -d` (stack-reset)
2. **Ordre d'application** :
   a. Nouveaux modèles `TodoList`, `ListMember`, `ListInvitation`
   b. Colonne `Todo.list_id` (nullable, pas de breaking existant)
   c. Modification `GET /todos` (BREAKING — auth required + filtre)
   d. Nouveaux endpoints `/lists`, `/lists/{id}/members`, `/invitations`
3. **Rollback** : supprimer les 3 nouvelles tables + retirer `list_id` de `todos` + revenir au `GET /todos` sans filtre

## Open Questions

- **Q1** : Faut-il qu'un `editor` puisse supprimer des todos dans la liste, ou seulement créer/éditer/compléter ?
- **Q2** : Un todo peut-il appartenir à plusieurs listes simultanément ? (Proposition : non pour v1 — `list_id` unique)
- **Q3** : Que se passe-t-il si le propriétaire supprime la liste — les todos sont-ils supprimés en cascade ou rendus "orphelins" (list_id = null) ?
