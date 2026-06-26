# Quickstart — Validation: Système de rappels

**Feature**: 001-todo-reminders
**Date**: 2026-06-26

## Prérequis

```bash
docker compose up -d
# API disponible sur http://localhost:8000
# UI disponible sur http://localhost:8080
```

## Scénario 1 — Deadline et statut visuel

```bash
# 1. Créer un todo avec deadline passée (doit être "en retard")
curl -s -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Todo en retard","deadline":"2026-01-01T10:00:00Z"}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print('deadline:', d['deadline'])"

# 2. Créer un todo avec deadline dans 12h (doit être "urgent")
DEADLINE=$(python3 -c "from datetime import datetime,timezone,timedelta; print((datetime.now(timezone.utc)+timedelta(hours=12)).isoformat())")
curl -s -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Todo urgent\",\"deadline\":\"$DEADLINE\"}"
```

**Vérification UI** : ouvrir http://localhost:8080
- "Todo en retard" → badge rouge visible
- "Todo urgent" → badge orange visible

## Scénario 2 — Récurrence quotidienne

```bash
# 1. Créer un todo récurrent
DEADLINE=$(python3 -c "from datetime import datetime,timezone,timedelta; print((datetime.now(timezone.utc)+timedelta(hours=2)).isoformat())")
ID=$(curl -s -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Standup quotidien\",\"deadline\":\"$DEADLINE\",\"recurrence\":\"daily\"}" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
echo "Todo créé id=$ID"

# 2. Le compléter → déclenche la création du suivant
curl -s -X PUT http://localhost:8000/todos/$ID \
  -H "Content-Type: application/json" \
  -d '{"completed":true}'

# 3. Vérifier que la liste contient un nouveau todo avec deadline +1 jour
curl -s http://localhost:8000/todos \
  | python3 -c "import sys,json; todos=json.load(sys.stdin); [print(t['title'], t['deadline'], t['completed']) for t in todos if 'Standup' in t['title']]"
```

**Résultat attendu** : deux todos "Standup quotidien" — le premier `completed: true`, le second `completed: false` avec deadline décalée de 24h.

## Scénario 3 — Validation refus récurrence sans deadline

```bash
curl -s -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Sans deadline","recurrence":"weekly"}' \
  -w "\nHTTP: %{http_code}"
# Attendu : HTTP 422
```

## Scénario 4 — Tests automatisés

```bash
# API
cd api && uv run pytest tests/ -k "reminder or deadline or recurrence" -v

# Frontend
cd web && npm run test -- --reporter=verbose
```
