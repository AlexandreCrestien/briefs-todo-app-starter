"""BDD step definitions for subtasks and dependencies feature."""

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("features/subtasks_dependencies.feature")


# ── Given ─────────────────────────────────────────────────────────────────────

@given(parsers.parse('a parent todo titled "{title}"'))
def create_parent_todo(client, context, title):
    r = client.post("/todos", json={"title": title})
    assert r.status_code == 201
    context["parent"] = r.json()
    context["parent_title"] = title


@given(parsers.parse('a todo titled "{title}"'))
def create_named_todo(client, context, title):
    r = client.post("/todos", json={"title": title})
    assert r.status_code == 201
    context.setdefault("named_todos", {})[title] = r.json()


@given(parsers.parse("{n:d} subtasks are created under that parent"))
def create_n_subtasks(client, context, n):
    parent_id = context["parent"]["id"]
    subtasks = []
    for i in range(n):
        r = client.post(f"/todos/{parent_id}/subtasks", json={"title": f"Subtask {i + 1}"})
        assert r.status_code == 201
        subtasks.append(r.json())
    context["subtasks"] = subtasks


# ── When ──────────────────────────────────────────────────────────────────────

@when(parsers.parse('a subtask titled "{title}" is created under the parent'))
def create_subtask_step(client, context, title):
    parent_id = context["parent"]["id"]
    context["response"] = client.post(f"/todos/{parent_id}/subtasks", json={"title": title})


@when(parsers.parse('"{blocker_title}" is added as a blocker of "{blocked_title}"'))
def add_blocker(client, context, blocker_title, blocked_title):
    blocker = context["named_todos"][blocker_title]
    blocked = context["named_todos"][blocked_title]
    context["response"] = client.post(
        f"/todos/{blocked['id']}/dependencies",
        json={"blocker_id": blocker["id"]},
    )
    context["blocked_id"] = blocked["id"]
    context["blocker_title"] = blocker_title


@when(parsers.parse("{n:d} subtask is marked as completed"))
def mark_n_subtasks_completed(client, context, n):
    for subtask in context["subtasks"][:n]:
        r = client.put(f"/todos/{subtask['id']}", json={"completed": True})
        assert r.status_code == 200


@when("both subtasks are marked as completed")
def mark_all_subtasks_completed(client, context):
    for subtask in context["subtasks"]:
        r = client.put(f"/todos/{subtask['id']}", json={"completed": True})
        assert r.status_code == 200


# ── Then ──────────────────────────────────────────────────────────────────────

@then("the subtask is returned with the parent id set")
def check_subtask_parent(context):
    assert context["response"].status_code == 201, context["response"].text
    data = context["response"].json()
    assert data["parent_id"] == context["parent"]["id"]


@then("the parent subtask list contains the new subtask")
def check_subtask_in_list(client, context):
    parent_id = context["parent"]["id"]
    r = client.get(f"/todos/{parent_id}/subtasks")
    assert r.status_code == 200
    titles = [s["title"] for s in r.json()]
    assert context["response"].json()["title"] in titles


@then(parsers.parse("the dependency is created with status {code:d}"))
def check_dep_status(context, code):
    assert context["response"].status_code == code, context["response"].text


@then(parsers.parse('the blockers list of "{blocked_title}" includes "{blocker_title}"'))
def check_blockers_list(client, context, blocked_title, blocker_title):
    blocked_id = context["blocked_id"]
    r = client.get(f"/todos/{blocked_id}/dependencies")
    assert r.status_code == 200
    blockers = r.json()["blockers"]
    titles = [b["title"] for b in blockers]
    assert blocker_title in titles


@then(parsers.parse("the parent todo progress is {pct:d}"))
def check_parent_progress(client, context, pct):
    parent_id = context["parent"]["id"]
    r = client.get(f"/todos/{parent_id}")
    assert r.status_code == 200
    assert r.json()["progress"] == pct, f"expected {pct}, got {r.json()['progress']}"


@then("the parent todo is automatically completed")
def check_parent_completed(client, context):
    parent_id = context["parent"]["id"]
    r = client.get(f"/todos/{parent_id}")
    assert r.status_code == 200
    assert r.json()["completed"] is True
