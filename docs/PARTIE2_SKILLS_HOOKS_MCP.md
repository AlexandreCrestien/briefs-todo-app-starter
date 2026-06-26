# Partie 2 — Skills, Commands, Hooks & MCP

Ce document explique ce qui a été mis en place pour étendre les capacités de l'agent Claude Code sur ce projet Todo App.

---

## Vue d'ensemble

L'objectif était d'équiper l'agent de quatre types de primitives :

| Primitive | Rôle | Déclenchement |
|-----------|------|---------------|
| **Skills** | Vérifications automatiques après une modification | Automatique (décrit dans CLAUDE.md) |
| **Commands** | Actions manuelles à la demande | `/project:<nom>` |
| **Hooks** | Garde-fous de sécurité sur les outils | Automatique avant chaque appel d'outil |
| **MCP** | Outils externes connectés à des services réels | Préfixe `mcp__<serveur>__` |

Tous les fichiers vivent dans `.claude/` à la racine du projet.

---

## Skills auto-déclenchées

Les skills sont des fichiers Markdown dans `.claude/commands/`. Chacun contient une section `## TRIGGER` qui indique à Claude quand l'invoquer automatiquement. L'agent les lit et s'auto-déclenche — aucune commande manuelle requise.

### `/project:check-api`
**Fichier :** `.claude/commands/check-api.md`

Déclenché après toute modification d'un fichier Python dans `api/`. Enchaîne deux étapes :
1. **Ruff** — lint statique pour détecter les erreurs de style et les bugs courants
2. **Pytest** — suite de tests complète en SQLite en mémoire (pas besoin de base de données active)

Si l'une des deux commandes échoue, l'agent corrige avant de considérer la tâche terminée.

```bash
cd api && uv run ruff check .
cd api && uv run pytest -q
```

---

### `/project:check-web`
**Fichier :** `.claude/commands/check-web.md`

Déclenché après toute modification dans `web/src/` ou `web/tests/`. Enchaîne :
1. **svelte-check** — vérification TypeScript et syntaxe Svelte 5
2. **vitest** — tests unitaires du frontend

```bash
cd web && npm run check
cd web && npm run test
```

La skill rappelle également les conventions clés : runes Svelte 5 uniquement, chemins `/api` relatifs jamais `localhost:8000`.

---

### `/project:check-docker`
**Fichier :** `.claude/commands/check-docker.md`

Déclenché après modification de `api/Dockerfile`, `web/Dockerfile`, `docker-compose.yml`, `docker-compose.override.yml` ou `web/nginx.conf`. Vérifie :
1. **`docker compose config`** — valide la syntaxe YAML Compose sans démarrer les services
2. **`docker compose build`** — construit les images pour détecter les erreurs Dockerfile

```bash
docker compose config --quiet
docker compose build
```

---

## Commands manuelles

Ces deux commandes s'invoquent manuellement via `/project:<nom>` quand on en a besoin.

### `/project:stack-reset`
**Fichier :** `.claude/commands/stack-reset.md`

Remet le stack Docker à zéro complet :
1. Arrête tous les conteneurs et supprime les volumes (`docker compose down -v`)
2. Rebuild sans cache si besoin (`docker compose build --no-cache`)
3. Redémarre le stack et vérifie que les trois services sont sains

Utile quand la base de données est corrompue, après un changement de dépendances, ou pour tester l'onboarding from scratch.

**Attention :** supprime toutes les données du volume `pgdata`. Le fichier avertit explicitement l'agent de demander confirmation avant d'exécuter.

---

### `/project:db-seed`
**Fichier :** `.claude/commands/db-seed.md`

Peuple la base avec 5 todos représentatifs (3 actifs, 2 complétés) via des appels `curl` à l'API. Utile pour :
- Tester les onglets de filtre (actifs / complétés)
- Avoir des données réalistes pour une démo
- Repartir sur un état cohérent après un `stack-reset`

La commande inclut aussi une vérification via le MCP postgres pour confirmer l'insertion directement en base.

---

## Hooks de sécurité

Les hooks sont des scripts Bash configurés dans `.claude/settings.json`. Ils s'exécutent **avant** chaque appel d'outil (événement `PreToolUse`) et bloquent l'action si une règle est violée (code de sortie `2`).

**Configuration dans `.claude/settings.json` :**
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "bash .claude/hooks/check-secrets-bash.sh" }]
      },
      {
        "matcher": "Write",
        "hooks": [
          { "type": "command", "command": "bash .claude/hooks/check-secrets-write.sh" },
          { "type": "command", "command": "bash .claude/hooks/run-specs-pre-edit.sh" }
        ]
      },
      {
        "matcher": "Edit",
        "hooks": [
          { "type": "command", "command": "bash .claude/hooks/check-secrets-edit.sh" },
          { "type": "command", "command": "bash .claude/hooks/run-specs-pre-edit.sh" }
        ]
      }
    ]
  }
}
```

### Hook Bash — `check-secrets-bash.sh`
Surveille les commandes shell avant exécution. Bloque :
- `git add` sur tout fichier `.env*` (sauf `.env.example`) — empêche le commit de secrets réels
- `rm` sur `.gitignore` — empêche d'exposer des fichiers jusqu'ici ignorés

### Hook Write — `check-secrets-write.sh`
Surveille les créations de fichiers. Bloque :
- L'écriture dans `.env`, `.env.local`, `.env.production` — ces fichiers ne doivent jamais être gérés par l'IA
- La présence de patterns de secrets dans le contenu : passwords, tokens, clés API, clés Anthropic (`sk-`), tokens GitHub (`ghp_`), clés AWS (`AKIA`)

### Hook Edit — `check-secrets-edit.sh`
Même logique que le hook Write, mais appliquée aux modifications de fichiers existants. Inspecte le champ `new_string` de l'outil Edit pour détecter des secrets injectés dans le code.

### Hook Write + Edit — `run-specs-pre-edit.sh`

Ajouté en Partie 4 (BDD). S'exécute **avant** chaque appel Write ou Edit et lance les specs
BDD correspondant au fichier ciblé. Si une spec échoue (exit 2), la modification est bloquée.

**Logique de routage :**

```
Fichier modifié
├── */api/*.py  ou  */api/tests/*
│       └── pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py
│               FAIL → exit 2 (bloque)   PASS → exit 0 (continue)
└── */web/src/* ou  */web/tests/*
        └── npm run test -- tests/steps/login_avatar.test.ts tests/steps/subtasks.test.ts
                FAIL → exit 2 (bloque)   PASS → exit 0 (continue)
```

Tout fichier hors de ces chemins (Docker, docs, config) passe sans exécuter de specs (exit 0).

Voir `docs/PARTIE4_BDD_SPEC_DRIVEN.md` pour la documentation complète.

---

## Serveurs MCP

Les MCP (Model Context Protocol) sont configurés dans `.mcp.json` à la racine. Ils donnent à l'agent accès à des outils externes avec leurs vraies données.

### `postgres` — Inspection de la base de données
**Outil :** `mcp__postgres__query`

Connecté à `postgresql://todouser:todopassword@localhost:5432/tododb`. Permet à l'agent d'interroger la base PostgreSQL directement, sans passer par l'API, tant que Docker tourne.

Exemples d'utilisation :
```sql
-- Vérifier le contenu après un db-seed
SELECT id, title, completed FROM todos ORDER BY id;

-- Inspecter le schéma
\d todos
```

---

### `fetch` — Requêtes HTTP
**Outil :** `mcp__fetch__fetch`

Permet à l'agent de faire des requêtes HTTP depuis l'extérieur du shell. Utile pour :
- Tester des endpoints de l'API en cours de développement
- Récupérer de la documentation externe
- Vérifier qu'un service répond correctement

---

### `github` — Gestion du dépôt
**Outil :** `mcp__github__*` (nécessite `GITHUB_TOKEN` en variable d'environnement)

Donne accès aux opérations GitHub : gestion des PR, issues, review de code, consultation des fichiers sur le remote. Utilisé notamment pour la review de PR et la gestion des retours.

---

## Résumé de la structure

```
.claude/
├── settings.json          # Configuration des hooks PreToolUse
├── settings.local.json    # Permissions locales (non committées)
├── commands/
│   ├── check-api.md       # Skill auto : lint + tests Python
│   ├── check-web.md       # Skill auto : type-check + tests Svelte
│   ├── check-docker.md    # Skill auto : validation Docker
│   ├── db-seed.md         # Command manuelle : données de test
│   └── stack-reset.md     # Command manuelle : reset complet
└── hooks/
    ├── check-secrets-bash.sh   # Bloque git add .env, rm .gitignore
    ├── check-secrets-write.sh  # Bloque écriture dans .env + patterns secrets
    ├── check-secrets-edit.sh   # Bloque édition de .env + patterns secrets
    └── run-specs-pre-edit.sh   # Lance les specs BDD avant Write/Edit (Partie 4)

.mcp.json                  # Serveurs MCP : postgres, fetch, github
```
