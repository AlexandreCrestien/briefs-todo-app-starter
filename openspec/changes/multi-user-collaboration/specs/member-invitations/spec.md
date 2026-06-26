## ADDED Requirements

### Requirement: Owner can invite a user by email
Le propriétaire d'une liste SHALL pouvoir inviter un utilisateur enregistré par son email avec un rôle (`viewer` ou `editor`). L'invitation crée un token UUID utilisable une seule fois, valable 7 jours.

#### Scenario: Successful invitation creation
- **WHEN** le propriétaire envoie `POST /lists/{id}/invitations` avec `email` et `role`
- **THEN** une `ListInvitation` est créée avec status `pending`
- **THEN** la réponse 201 contient `invitation_token`, `invitee_email`, `role`, `expires_at`

#### Scenario: Cannot invite non-registered email
- **WHEN** le propriétaire envoie une invitation pour un email qui n'existe pas dans `users`
- **THEN** la réponse est 404 avec message "User not found"

#### Scenario: Cannot invite existing member
- **WHEN** le propriétaire invite un email déjà membre de la liste
- **THEN** la réponse est 409 Conflict

#### Scenario: Only owner can create invitations
- **WHEN** un membre `editor` envoie `POST /lists/{id}/invitations`
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Invited user can accept an invitation
L'utilisateur invité SHALL pouvoir accepter une invitation via son token. L'acceptation crée un enregistrement `ListMember` et invalide le token.

#### Scenario: Successful invitation acceptance
- **WHEN** l'utilisateur invité envoie `POST /invitations/{token}/accept`
- **THEN** un `ListMember` est créé avec le rôle défini dans l'invitation
- **THEN** l'invitation passe au status `accepted`
- **THEN** la réponse 200 contient `list_id`, `role`, `list_name`

#### Scenario: Expired token is rejected
- **WHEN** l'utilisateur envoie `POST /invitations/{token}/accept` avec un token expiré (> 7 jours)
- **THEN** la réponse est 410 Gone avec message "Invitation expired"

#### Scenario: Already-used token is rejected
- **WHEN** l'utilisateur envoie `POST /invitations/{token}/accept` avec un token déjà `accepted`
- **THEN** la réponse est 409 Conflict avec message "Invitation already used"

#### Scenario: Wrong user cannot accept invitation
- **WHEN** un utilisateur différent de l'invité envoie `POST /invitations/{token}/accept`
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Owner can revoke access
Le propriétaire SHALL pouvoir révoquer l'accès d'un membre à tout moment en supprimant son `ListMember`.

#### Scenario: Owner revokes a member
- **WHEN** le propriétaire envoie `DELETE /lists/{id}/members/{user_id}`
- **THEN** le `ListMember` est supprimé
- **THEN** la réponse est 204 No Content
- **THEN** l'ex-membre ne voit plus les todos de cette liste dans `GET /todos`

#### Scenario: Member cannot revoke another member
- **WHEN** un membre `editor` envoie `DELETE /lists/{id}/members/{other_user_id}`
- **THEN** la réponse est 403 Forbidden

---

### Requirement: Member can leave a list
Un membre non-propriétaire SHALL pouvoir se retirer lui-même d'une liste.

#### Scenario: Member leaves a list
- **WHEN** un membre envoie `DELETE /lists/{id}/members/me`
- **THEN** son `ListMember` est supprimé
- **THEN** la réponse est 204 No Content
- **THEN** les todos de la liste n'apparaissent plus dans son `GET /todos`
