# Feature Specification: Système de rappels sur les todos

**Feature Branch**: `001-todo-reminders`

**Created**: 2026-06-26

**Status**: Draft

**Input**: User description: "Système de rappels sur les todos : permettre de configurer une deadline (date/heure limite) et une récurrence (quotidienne, hebdomadaire, mensuelle) sur chaque todo. Quand la deadline approche ou est dépassée, le todo est visuellement marqué en retard dans l'UI. L'agent choisit le canal de notification (in-app uniquement pour v1), le format de stockage et la gestion des todos récurrents (création automatique d'une copie quand le todo est complété)."

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Configurer une deadline sur un todo (Priority: P1)

Un utilisateur veut s'assurer de terminer un todo avant une date limite. Il ouvre un todo existant, saisit une date et une heure de deadline, et sauvegarde. À partir de ce moment, le todo affiche la deadline. Quand la deadline est dans les 24 heures, le todo passe en état "urgent". Quand la deadline est dépassée, il passe en état "en retard".

**Why this priority**: La deadline est la valeur minimale viable du système de rappels — sans elle, aucune autre fonctionnalité de rappel n'a de sens.

**Independent Test**: Peut être testé seul en créant un todo, en lui assignant une deadline passée, et en vérifiant que l'UI affiche un indicateur visuel "en retard" sans aucun autre composant de la feature.

**Acceptance Scenarios**:

1. **Given** un todo sans deadline, **When** l'utilisateur saisit une date/heure future et sauvegarde, **Then** la deadline est affichée sur le todo au format lisible (ex. "26 juin 2026 à 18h00").
2. **Given** un todo avec une deadline dans moins de 24 heures, **When** l'utilisateur charge la page, **Then** le todo affiche un badge orange "Urgent".
3. **Given** un todo avec une deadline dépassée, **When** l'utilisateur charge la page, **Then** le todo affiche un badge rouge "En retard".
4. **Given** un todo avec une deadline, **When** l'utilisateur supprime la deadline, **Then** le todo revient à son état normal sans badge.

---

### User Story 2 — Configurer une récurrence sur un todo (Priority: P2)

Un utilisateur a des tâches répétitives (rapport hebdomadaire, sauvegarde mensuelle). Il configure une récurrence (quotidienne / hebdomadaire / mensuelle) sur un todo. Quand ce todo est marqué comme complété, le système crée automatiquement une nouvelle occurrence du todo avec la prochaine deadline calculée.

**Why this priority**: La récurrence dépend de la deadline (P1) pour calculer la prochaine échéance. Elle amplifie la valeur du système pour les tâches routinières.

**Independent Test**: Peut être testé en créant un todo récurrent, en le complétant, et en vérifiant que la liste affiche un nouveau todo identique avec une deadline décalée d'une période.

**Acceptance Scenarios**:

1. **Given** un todo avec une deadline et une récurrence "hebdomadaire", **When** l'utilisateur le marque comme complété, **Then** un nouveau todo identique apparaît dans la liste avec une deadline décalée de 7 jours.
2. **Given** un todo avec une récurrence "mensuelle" complété le 15 juin, **Then** le nouveau todo a une deadline au 15 juillet.
3. **Given** un todo avec une récurrence "quotidienne" complété, **Then** le nouveau todo a une deadline au lendemain à la même heure.
4. **Given** un todo sans deadline, **When** l'utilisateur tente de configurer une récurrence, **Then** le système lui demande d'abord de définir une deadline.

---

### User Story 3 — Visualiser les todos urgents et en retard (Priority: P3)

Un utilisateur veut identifier rapidement quels todos nécessitent son attention immédiate. La liste des todos affiche visuellement les états "urgent" et "en retard" sans que l'utilisateur ait besoin d'ouvrir chaque todo.

**Why this priority**: Améliore l'utilité de P1 en rendant les informations d'urgence visibles au premier coup d'œil, sans action supplémentaire de l'utilisateur.

**Independent Test**: Peut être testé en créant plusieurs todos avec des deadlines variées (passée, dans 12h, dans 48h) et en vérifiant que les badges et couleurs correspondent à chaque état.

**Acceptance Scenarios**:

1. **Given** une liste contenant des todos avec différents états de deadline, **When** l'utilisateur charge la page, **Then** les todos "en retard" sont mis en évidence visuellement (badge rouge, bordure rouge) et les todos "urgents" avec un badge orange.
2. **Given** un todo "en retard", **When** l'utilisateur le marque comme complété, **Then** les indicateurs visuels d'urgence disparaissent immédiatement.
3. **Given** un filtre actif "actif" ou "complété", **When** la liste est filtrée, **Then** les badges de statut deadline restent visibles sur les todos affichés.

---

### Edge Cases

- Que se passe-t-il si l'utilisateur configure une deadline dans le passé à la création ? → Le todo est immédiatement marqué "en retard".
- Que se passe-t-il si un todo récurrent complété génère un todo dont la deadline calculée est déjà dans le passé (ex. l'utilisateur a complété avec du retard) ? → Le nouveau todo hérite d'une deadline calculée depuis la deadline originale (pas depuis la date de complétion).
- Que se passe-t-il si la deadline est exactement à l'heure actuelle ? → Le todo passe en état "en retard".
- Un todo avec sous-tâches et deadline : la deadline s'applique uniquement au todo parent, pas aux sous-tâches.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Le système DOIT permettre d'associer une date et une heure de deadline à tout todo.
- **FR-002**: Le système DOIT calculer en temps réel l'état de deadline d'un todo (normal / urgent / en retard) lors du chargement de la liste.
- **FR-003**: L'interface DOIT afficher un indicateur visuel distinct pour les états "urgent" (deadline < 24h) et "en retard" (deadline dépassée).
- **FR-004**: Le système DOIT permettre de supprimer la deadline d'un todo.
- **FR-005**: Le système DOIT permettre de configurer une récurrence (quotidienne / hebdomadaire / mensuelle) sur un todo possédant une deadline.
- **FR-006**: Quand un todo récurrent est marqué comme complété, le système DOIT créer automatiquement un nouveau todo avec les mêmes titre, description et récurrence, et une deadline calculée selon la période configurée depuis la deadline originale.
- **FR-007**: La deadline et la récurrence DOIVENT être éditables via le formulaire d'édition du todo existant.
- **FR-008**: Le système DOIT conserver la deadline et la récurrence au chargement de page (persistance en base de données).

### Key Entities

- **Todo** (étendu): entité existante — ajout des champs `deadline` (date/heure optionnelle) et `recurrence` (enum : none / daily / weekly / monthly).
- **TodoStatus**: valeur calculée à la volée — `normal`, `urgent`, `overdue` — basée sur la deadline et l'heure courante, non stockée en base.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un utilisateur peut configurer une deadline sur un todo en moins de 30 secondes.
- **SC-002**: Les todos en retard et urgents sont immédiatement identifiables sans ouvrir un todo (visible directement dans la liste).
- **SC-003**: Quand un todo récurrent est complété, la nouvelle occurrence apparaît dans la liste sans action supplémentaire de l'utilisateur.
- **SC-004**: 100% des todos avec deadline affichent le bon statut visuel (normal / urgent / en retard) selon l'heure courante.
- **SC-005**: La deadline et la récurrence survivent à un rechargement de page.

---

## Assumptions

- Le canal de notification est **in-app uniquement** pour cette version (pas d'email, push, ou SMS).
- L'état "urgent" est défini comme une deadline dans les **24 heures** à venir.
- Pour les todos récurrents, la nouvelle deadline est calculée depuis la **deadline originale** (pas depuis la date de complétion), pour éviter la dérive temporelle.
- La récurrence n'est disponible que sur les todos **avec** une deadline définie.
- Les sous-tâches n'héritent pas de la deadline du parent.
- L'utilisateur n'a pas besoin d'être connecté pour utiliser les deadlines (la feature est disponible pour tous les todos, authentifiés ou non).
- La timezone utilisée est celle **du navigateur de l'utilisateur**.
