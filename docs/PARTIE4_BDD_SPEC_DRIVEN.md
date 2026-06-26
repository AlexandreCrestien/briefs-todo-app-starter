# Partie 4 — Spec Driven Development (BDD)

Ce document décrit les frameworks BDD mis en place, les specs Gherkin écrites,
le code implémenté pour les faire passer, et le hook PreToolUse qui protège les
specs contre les régressions.

---

## Vue d'ensemble

| Couche | Framework | Fichiers de specs | Fichiers d'étapes |
|--------|-----------|-------------------|-------------------|
| API Python | pytest-bdd 8.x | `api/tests/features/*.feature` | `api/tests/test_bdd_*.py` |
| Frontend TS | @amiceli/vitest-cucumber 3.x | `web/tests/features/*.feature` | `web/tests/steps/*.test.ts` |

Les specs Gherkin couvrent deux features :

| Feature | Scénarios |
|---------|-----------|
| Login & avatar | Inscription+avatar, login, login invalide, logout, avatar sur todos |
| Sous-tâches & dépendances | Sous-tâche liée, dépendance bloquante, progression auto du parent |

---

## 1. Frameworks BDD

### pytest-bdd (Python)

Installé dans `api/pyproject.toml` en dépendance de dev :

```toml
[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "pytest-bdd>=7.0.0",   # ← BDD
    "pytest-cov>=7.1.0",
    ...
]
```

**Fonctionnement :**
- Les fichiers `.feature` vivent dans `api/tests/features/`
- Les step definitions sont dans `api/tests/test_bdd_*.py`
- La macro `scenarios("features/mon_fichier.feature")` en tête de fichier lie
  les scénarios Gherkin aux tests pytest
- Les steps partagent un état via la fixture `context` (dict mutable)

**Fixture `context` dans `api/tests/conftest.py` :**

```python
@pytest.fixture
def context() -> dict:
    """Shared mutable dict for passing state between BDD steps."""
    return {}
```

**Exemple de step definitions :**

```python
from pytest_bdd import given, when, then, parsers, scenarios

scenarios("features/login_avatar.feature")

@given(parsers.parse('a registered user with email "{email}"'))
def registered_user(client, context, email):
    r = client.post("/auth/register", json={"email": email, "password": "Passw0rd!"})
    assert r.status_code == 201
    context["user"] = r.json()

@when("the user logs in with correct credentials")
def login_correct(client, context):
    context["response"] = client.post("/auth/login",
        json={"email": context["email"], "password": context["pwd"]})

@then(parsers.parse("the login succeeds with status {code:d}"))
def check_login_status(context, code):
    assert context["response"].status_code == code
```

---

### @amiceli/vitest-cucumber (TypeScript)

Installé dans `web/package.json` :

```bash
npm install --save-dev @amiceli/vitest-cucumber
```

> **Note de compatibilité :** la version 6.x+ exige vitest ≥ 4.  
> Ce projet utilise vitest 2.x → installer la version **3.x** (`@amiceli/vitest-cucumber@3.2.0`).

**Fonctionnement :**
- Les fichiers `.feature` vivent dans `web/tests/features/`
- Les step definitions sont dans `web/tests/steps/*.test.ts`
- `loadFeature` charge le fichier Gherkin, `describeFeature` structure les tests

**Exemple de step definitions :**

```ts
import { describeFeature, loadFeature } from '@amiceli/vitest-cucumber'
import { expect, vi } from 'vitest'
import { api } from '$lib/api'

const feature = await loadFeature(
  path.join(__dirname, '../features/login_avatar.feature')
)

describeFeature(feature, ({ Scenario }) => {
  Scenario('Login returns an access token', ({ Given, When, Then }) => {
    let result: TokenResponse

    Given('the fetch mock returns a 200 token response', () => {
      // mock applied in When (see pitfall below)
    })

    When('the api logs in with email and password', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
        new Response(JSON.stringify(SAMPLE_TOKEN), {
          status: 200, headers: { 'Content-Type': 'application/json' }
        })
      ))
      result = await api.login({ email: 'test@example.com', password: 'pass' })
    })

    Then('the result contains an access token string', () => {
      expect(typeof result.access_token).toBe('string')
    })
  })
})
```

#### ⚠️ Piège : `afterEach` entre les steps

Dans vitest-cucumber, chaque step (`Given`, `When`, `Then`) devient un `it()` distinct.
Un `afterEach` déclaré au niveau du fichier s'exécute **entre chaque step**, pas entre
les scénarios. Conséquence : si `vi.stubGlobal('fetch', ...)` est appelé dans `Given`
et que `afterEach` appelle `vi.unstubAllGlobals()`, le mock est supprimé avant `When`.

**Règle :** mettre `vi.stubGlobal(...)` dans le step **`When`** (qui fait l'appel réseau),
pas dans `Given`.

```ts
// ✅ Correct
When('the api logs in', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(...))  // set up HERE
  result = await api.login(...)
})

// ❌ Incorreect — mock effacé par afterEach avant When
Given('the mock is set up', () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(...))
})
```

---

## 2. Specs Gherkin

### Feature 1 — Login et avatar (`login_avatar.feature`)

```gherkin
Feature: Login and avatar management

  Scenario: Register a new account and immediately upload an avatar
    Given a new user registers with email "eve@example.com"
    And the newly registered user is authenticated
    When the user uploads an avatar image
    Then the user profile contains an avatar url

  Scenario: Login with valid credentials
    Given a registered user with email "bob@example.com"
    When the user logs in with correct credentials
    Then the login succeeds with status 200
    And the response contains an access token

  Scenario: Login with wrong credentials is rejected
    Given a registered user with email "carol@example.com"
    When the user logs in with wrong credentials
    Then the login is rejected with status 401

  Scenario: Login and then logout
    Given a registered user with email "frank@example.com"
    And the user is authenticated
    When the user logs out
    Then the logout response is 200

  Scenario: Avatar is visible on todos assigned to the user
    Given a registered user with email "dave@example.com"
    And the user is authenticated
    When the user uploads an avatar image
    And the user creates a todo assigned to themselves
    Then the todo response includes the assigned user avatar url
```

### Feature 2 — Sous-tâches & dépendances (`subtasks_dependencies.feature`)

```gherkin
Feature: Subtasks and dependencies

  Scenario: Create a subtask linked to a parent todo
    Given a parent todo titled "Build API"
    When a subtask titled "Write models" is created under the parent
    Then the subtask is returned with the parent id set
    And the parent subtask list contains the new subtask

  Scenario: Define a blocking dependency between todos
    Given a todo titled "Deploy to production"
    And a todo titled "Write tests"
    When "Write tests" is added as a blocker of "Deploy to production"
    Then the dependency is created with status 201
    And the blockers list of "Deploy to production" includes "Write tests"

  Scenario: Parent progress updates when subtasks are completed
    Given a parent todo titled "Launch product"
    And 2 subtasks are created under that parent
    When 1 subtask is marked as completed
    Then the parent todo progress is 50
    When both subtasks are marked as completed
    Then the parent todo progress is 100
    And the parent todo is automatically completed
```

---

## 3. Code implémenté

### Nouveaux modèles (`api/models.py`)

| Modèle | Champs clés | Rôle |
|--------|-------------|------|
| `User` | `id`, `email`, `password_hash`, `avatar_path`, `created_at` | Compte utilisateur |
| `Todo` | + `parent_id` (FK self), `assigned_to` (FK users), `progress` | Étendu |
| `TodoDependency` | `blocker_id` (FK todos), `blocked_id` (FK todos) | Relation bloquant/bloqué |

### Authentification (`api/auth.py`)

| Fonction | Rôle |
|----------|------|
| `hash_password(plain)` | Hachage bcrypt |
| `verify_password(plain, hashed)` | Vérification bcrypt |
| `create_access_token(user_id)` | Génère un JWT (PyJWT, 24h) |
| `get_current_user_id(token)` | Décode le JWT, retourne `int \| None` |
| `require_current_user_id(token)` | Dépendance FastAPI — 401 si absent |

La clé de signature JWT est lue depuis la variable d'environnement `JWT_SIGNING_KEY`
(fallback sur une valeur de dev). **Ne jamais hardcoder la clé en production.**

### Nouveaux endpoints

| Méthode | Chemin | Auth | Description |
|---------|--------|------|-------------|
| `POST` | `/auth/register` | — | Inscription (email + password) |
| `POST` | `/auth/login` | — | Login → JWT access token |
| `POST` | `/auth/logout` | — | Logout stateless (informe le client) |
| `GET` | `/users/me` | ✓ Bearer | Profil de l'utilisateur courant |
| `POST` | `/users/me/avatar` | ✓ Bearer | Upload d'avatar (multipart) |
| `GET` | `/users/{id}/avatar` | — | Téléchargement de l'avatar |
| `GET` | `/todos/{id}/subtasks` | — | Liste des sous-tâches |
| `POST` | `/todos/{id}/subtasks` | — | Créer une sous-tâche |
| `GET` | `/todos/{id}/dependencies` | — | Infos bloquants/bloqués |
| `POST` | `/todos/{id}/dependencies` | — | Ajouter un bloquant (`blocker_id`) |
| `DELETE` | `/todos/dependencies/{dep_id}` | — | Supprimer une dépendance |

### Progression automatique

Quand une sous-tâche est mise à jour via `PUT /todos/{id}` et que `completed` change :

```
progress = round(done_subtasks / total_subtasks * 100)
parent.completed = (progress == 100)
```

La logique vit dans `crud._recalculate_progress(db, parent_id)`.

### Stockage des avatars

Les fichiers sont sauvegardés dans `api/avatars/` (configurable via la variable
d'environnement `AVATAR_DIR`). L'URL retournée dans les réponses est `/users/{id}/avatar`
(servi par `FileResponse`).

### Frontend

| Fichier | Rôle |
|---------|------|
| `src/lib/auth.ts` | `persistToken`, `clearToken`, `loadPersistedToken` (localStorage) |
| `src/lib/api.ts` | Ajout de `register`, `login`, `logout`, `uploadAvatar`, `listSubtasks`, `createSubtask`, `getDependencies`, `addDependency`, `removeDependency` |
| `src/lib/types.ts` | Ajout de `User`, `UserCreate`, `TokenResponse`, `DependencyCreate`, `DependencyResponse`, `DependencyInfo` |
| `src/lib/components/LoginForm.svelte` | Formulaire login/register avec toggle |
| `src/lib/components/SubtaskList.svelte` | Liste de sous-tâches avec toggle et ajout inline |
| `src/lib/components/TodoItem.svelte` | Avatar assigné + barre de progression + bouton subtasks |
| `src/routes/+page.svelte` | Header auth (avatar + sign out), login panel, auto-assign à la création |

---

## 4. Hook PreToolUse — Protection des specs

### Configuration (`/.claude/settings.json`)

Le hook `run-specs-pre-edit.sh` est branché sur **Edit** et **Write** en supplément
des hooks de sécurité existants :

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write",
        "hooks": [
          { "command": "bash .claude/hooks/check-secrets-write.sh" },
          { "command": "bash .claude/hooks/run-specs-pre-edit.sh" }
        ]
      },
      {
        "matcher": "Edit",
        "hooks": [
          { "command": "bash .claude/hooks/check-secrets-edit.sh" },
          { "command": "bash .claude/hooks/run-specs-pre-edit.sh" }
        ]
      }
    ]
  }
}
```

### Logique du hook (`/.claude/hooks/run-specs-pre-edit.sh`)

```
Fichier modifié
    │
    ├── */api/*.py  ou  */api/tests/*
    │       └── uv run pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py
    │               ├── PASS → exit 0 (modification autorisée)
    │               └── FAIL → exit 2 (modification bloquée)
    │
    └── */web/src/*  ou  */web/tests/*
            └── npm run test -- tests/steps/login_avatar.test.ts tests/steps/subtasks.test.ts
                    ├── PASS → exit 0 (modification autorisée)
                    └── FAIL → exit 2 (modification bloquée)
```

**Comportement en cas d'échec :**

```
🔍 [SPEC HOOK] Running Python BDD specs before editing api/crud.py…
FAILED tests/test_bdd_login_avatar.py::test_login_and_then_logout
🚫 [SPEC HOOK] BDD specs FAILED — fix them before editing this file.
```

Claude Code affiche le message d'erreur et ne procède pas à la modification.

### Cycle de développement attendu

```
1. Écrire/modifier une spec Gherkin (.feature)
2. Écrire les step definitions
3. Implémenter le code → specs passent
4. Désormais : toute modification qui casse une spec est bloquée par le hook
```

---

## 5. Résultats des tests

### Python (api/)

```
pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py --no-cov

tests/test_bdd_login_avatar.py::test_register_a_new_account_and_immediately_upload_an_avatar  PASSED
tests/test_bdd_login_avatar.py::test_login_with_valid_credentials                              PASSED
tests/test_bdd_login_avatar.py::test_login_with_wrong_credentials_is_rejected                  PASSED
tests/test_bdd_login_avatar.py::test_login_and_then_logout                                     PASSED
tests/test_bdd_login_avatar.py::test_avatar_is_visible_on_todos_assigned_to_the_user           PASSED
tests/test_bdd_subtasks.py::test_create_a_subtask_linked_to_a_parent_todo                     PASSED
tests/test_bdd_subtasks.py::test_define_a_blocking_dependency_between_todos                    PASSED
tests/test_bdd_subtasks.py::test_parent_progress_updates_when_subtasks_are_completed           PASSED

8 passed — couverture globale 88% (≥ 80% requis)
```

### Frontend (web/)

```
vitest run tests/steps/login_avatar.test.ts tests/steps/subtasks.test.ts

Login and avatar management (frontend)
  ✓ Register a new user via the api client          (3 steps)
  ✓ Login returns an access token                   (3 steps)
  ✓ Login failure throws an error                   (3 steps)
  ✓ Logout clears the api token                     (3 steps)
  ✓ Avatar upload sends multipart form data         (3 steps)

Subtasks and dependencies (frontend)
  ✓ List subtasks for a todo                        (3 steps)
  ✓ Create a subtask under a parent todo            (3 steps)
  ✓ Add a dependency between two todos              (3 steps)
  ✓ Get dependency info for a todo                  (3 steps)

27 passed
```

---

## 6. Structure des fichiers

```
api/
├── auth.py                          ← JWT + bcrypt (nouveau)
├── models.py                        ← User, TodoDependency, Todo étendu
├── schemas.py                       ← UserCreate/Response, TokenResponse, DependencyCreate/Response
├── crud.py                          ← CRUD User, sous-tâches, dépendances, _recalculate_progress
├── main.py                          ← Routes auth, avatar, subtasks, dependencies
├── avatars/                         ← Fichiers avatar uploadés
└── tests/
    ├── conftest.py                  ← Fixture context ajoutée
    ├── features/
    │   ├── login_avatar.feature     ← Specs Gherkin Feature 1
    │   └── subtasks_dependencies.feature  ← Specs Gherkin Feature 2
    ├── test_bdd_login_avatar.py     ← Step defs Feature 1
    └── test_bdd_subtasks.py         ← Step defs Feature 2

web/
├── src/lib/
│   ├── auth.ts                      ← persistToken / clearToken / loadPersistedToken (nouveau)
│   ├── api.ts                       ← Étendu : auth, subtasks, dependencies
│   ├── types.ts                     ← Étendu : User, Dependency*
│   └── components/
│       ├── TodoItem.svelte          ← Avatar + progress bar + subtasks button
│       ├── LoginForm.svelte         ← Formulaire login/register (nouveau)
│       └── SubtaskList.svelte       ← Liste sous-tâches inline (nouveau)
├── tests/
│   ├── features/
│   │   ├── login_avatar.feature     ← Specs Gherkin frontend Feature 1
│   │   └── subtasks_dependencies.feature  ← Specs Gherkin frontend Feature 2
│   └── steps/
│       ├── login_avatar.test.ts     ← Step defs frontend Feature 1
│       └── subtasks.test.ts         ← Step defs frontend Feature 2
└── package.json                     ← + @amiceli/vitest-cucumber@3.2.0

.claude/
├── settings.json                    ← run-specs-pre-edit.sh ajouté sur Edit + Write
└── hooks/
    └── run-specs-pre-edit.sh        ← Hook BDD (nouveau)
```

---

*Last updated: 2026-06-25*
