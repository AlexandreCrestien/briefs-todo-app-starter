"""BDD step definitions for reminders feature."""

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("features/reminders.feature")


# ── Given ─────────────────────────────────────────────────────────────────────

@given("la base de données est vide")
def empty_db(client):
    pass


@given(parsers.parse('il existe un todo récurrent "{title}" avec deadline "{deadline}" et recurrence "{recurrence}"'))
def create_recurring_todo(client, context, title, deadline, recurrence):
    r = client.post("/todos", json={"title": title, "deadline": deadline, "recurrence": recurrence})
    assert r.status_code == 201
    context["todo"] = r.json()


@given(parsers.parse('il existe un todo "{title}" sans récurrence'))
def create_simple_todo(client, context, title):
    r = client.post("/todos", json={"title": title})
    assert r.status_code == 201
    context["todo"] = r.json()


# ── When ──────────────────────────────────────────────────────────────────────

@when(parsers.parse('je crée un todo avec le titre "{title}" et la deadline "{deadline}"'))
def create_todo_with_deadline(client, context, title, deadline):
    r = client.post("/todos", json={"title": title, "deadline": deadline})
    context["response"] = r
    context["todo"] = r.json() if r.status_code == 201 else {}


@when(parsers.parse('je tente de créer un todo avec recurrence "{recurrence}" et sans deadline'))
def create_todo_recurrence_no_deadline(client, context, recurrence):
    r = client.post("/todos", json={"title": "Test", "recurrence": recurrence})
    context["response"] = r


@when("je complète ce todo")
def complete_todo(client, context):
    todo_id = context["todo"]["id"]
    r = client.put(f"/todos/{todo_id}", json={"completed": True})
    context["response"] = r


# ── Then ──────────────────────────────────────────────────────────────────────

@then("le todo retourné contient une deadline non nulle")
def todo_has_deadline(context):
    assert context["todo"].get("deadline") is not None


@then(parsers.parse('le champ recurrence vaut "{value}"'))
def todo_recurrence_equals(context, value):
    assert context["todo"].get("recurrence") == value


@then(parsers.parse("la réponse est {status:d}"))
def response_status(context, status):
    assert context["response"].status_code == status


@then(parsers.parse('la liste contient {n:d} todos avec le titre "{title}"'))
def list_contains_n_todos(client, context, n, title):
    todos = client.get("/todos").json()
    matching = [t for t in todos if t["title"] == title]
    context["matching_todos"] = matching
    assert len(matching) == n


@then(parsers.parse('un todo est complété et l\'autre a une deadline au "{date_prefix}"'))
def one_completed_one_pending_with_date(context, date_prefix):
    matching = context["matching_todos"]
    completed = [t for t in matching if t["completed"]]
    pending = [t for t in matching if not t["completed"]]
    assert len(completed) == 1
    assert len(pending) == 1
    assert pending[0]["deadline"] is not None
    assert date_prefix in pending[0]["deadline"]
