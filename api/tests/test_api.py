"""Integration-style tests against the FastAPI app via TestClient."""


def test_list_todos_empty(client):
    response = client.get("/todos")
    assert response.status_code == 200
    assert response.json() == []


def test_create_todo(client):
    response = client.post(
        "/todos",
        json={"title": "Write tests", "description": "with pytest"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["title"] == "Write tests"
    assert body["description"] == "with pytest"
    assert body["completed"] is False
    assert "created_at" in body


def test_create_todo_validation_error(client):
    response = client.post("/todos", json={"title": ""})
    assert response.status_code == 422


def test_get_todo(client):
    created = client.post("/todos", json={"title": "Read book"}).json()

    response = client.get(f"/todos/{created['id']}")

    assert response.status_code == 200
    assert response.json()["title"] == "Read book"


def test_get_todo_not_found(client):
    response = client.get("/todos/9999")
    assert response.status_code == 404


def test_update_todo(client):
    created = client.post("/todos", json={"title": "Old title"}).json()

    response = client.put(
        f"/todos/{created['id']}",
        json={"title": "New title", "completed": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["completed"] is True


def test_update_todo_not_found(client):
    response = client.put("/todos/9999", json={"title": "nope"})
    assert response.status_code == 404


def test_delete_todo(client):
    created = client.post("/todos", json={"title": "Delete me"}).json()

    response = client.delete(f"/todos/{created['id']}")

    assert response.status_code == 204
    assert client.get(f"/todos/{created['id']}").status_code == 404


def test_delete_todo_not_found(client):
    response = client.delete("/todos/9999")
    assert response.status_code == 404


# ── Deadline & Recurrence ─────────────────────────────────────────────────────

def test_create_todo_with_deadline(client):
    response = client.post(
        "/todos",
        json={"title": "Deadline todo", "deadline": "2026-07-04T18:00:00Z"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["deadline"] is not None
    assert "2026-07-04" in body["deadline"]
    assert body["recurrence"] == "none"


def test_update_todo_deadline(client):
    created = client.post("/todos", json={"title": "No deadline"}).json()
    response = client.put(
        f"/todos/{created['id']}",
        json={"deadline": "2026-12-31T23:59:00Z"},
    )
    assert response.status_code == 200
    assert response.json()["deadline"] is not None


def test_create_todo_recurrence_without_deadline_returns_422(client):
    response = client.post(
        "/todos",
        json={"title": "Weekly with no deadline", "recurrence": "weekly"},
    )
    assert response.status_code == 422


def test_create_todo_with_deadline_and_recurrence(client):
    response = client.post(
        "/todos",
        json={
            "title": "Weekly report",
            "deadline": "2026-07-04T18:00:00Z",
            "recurrence": "weekly",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["recurrence"] == "weekly"
    assert body["deadline"] is not None


def test_complete_recurring_todo_creates_new_todo(client):
    created = client.post(
        "/todos",
        json={
            "title": "Daily standup",
            "deadline": "2026-07-01T09:00:00Z",
            "recurrence": "daily",
        },
    ).json()

    client.put(f"/todos/{created['id']}", json={"completed": True})

    todos = client.get("/todos").json()
    standups = [t for t in todos if t["title"] == "Daily standup"]
    assert len(standups) == 2
    completed = [t for t in standups if t["completed"]]
    pending = [t for t in standups if not t["completed"]]
    assert len(completed) == 1
    assert len(pending) == 1
    assert "2026-07-02" in pending[0]["deadline"]


# ── TodoList & Collaboration ──────────────────────────────────────────────────

def test_create_list(client):
    # Register + login
    client.post("/auth/register", json={"email": "owner@test.com", "password": "secret123"})
    token = client.post("/auth/login", json={"email": "owner@test.com", "password": "secret123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/lists", json={"name": "My List"}, headers=headers)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "My List"
    assert body["role"] == "owner"


def test_get_lists(client):
    client.post("/auth/register", json={"email": "lister@test.com", "password": "secret123"})
    token = client.post("/auth/login", json={"email": "lister@test.com", "password": "secret123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/lists", json={"name": "List A"}, headers=headers)
    r = client.get("/lists", headers=headers)
    assert r.status_code == 200
    assert any(lst["name"] == "List A" for lst in r.json())


def test_create_invitation(client):
    client.post("/auth/register", json={"email": "inv_owner@test.com", "password": "secret123"})
    client.post("/auth/register", json={"email": "invitee@test.com", "password": "secret123"})
    token = client.post("/auth/login", json={"email": "inv_owner@test.com", "password": "secret123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    list_id = client.post("/lists", json={"name": "Shared"}, headers=headers).json()["id"]
    r = client.post(f"/lists/{list_id}/invitations", json={"email": "invitee@test.com", "role": "editor"}, headers=headers)
    assert r.status_code == 201
    assert "invitation_token" in r.json()


def test_accept_invitation(client):
    client.post("/auth/register", json={"email": "acc_owner@test.com", "password": "secret123"})
    client.post("/auth/register", json={"email": "acc_invitee@test.com", "password": "secret123"})
    owner_token = client.post("/auth/login", json={"email": "acc_owner@test.com", "password": "secret123"}).json()["access_token"]
    invitee_token = client.post("/auth/login", json={"email": "acc_invitee@test.com", "password": "secret123"}).json()["access_token"]

    list_id = client.post("/lists", json={"name": "Collab"}, headers={"Authorization": f"Bearer {owner_token}"}).json()["id"]
    inv_token = client.post(
        f"/lists/{list_id}/invitations",
        json={"email": "acc_invitee@test.com", "role": "editor"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["invitation_token"]

    r = client.post(f"/invitations/{inv_token}/accept", headers={"Authorization": f"Bearer {invitee_token}"})
    assert r.status_code == 200
    assert r.json()["role"] == "editor"


def test_todo_visibility_scoped_to_user(client):
    client.post("/auth/register", json={"email": "vis_a@test.com", "password": "secret123"})
    client.post("/auth/register", json={"email": "vis_b@test.com", "password": "secret123"})
    token_a = client.post("/auth/login", json={"email": "vis_a@test.com", "password": "secret123"}).json()["access_token"]
    token_b = client.post("/auth/login", json={"email": "vis_b@test.com", "password": "secret123"}).json()["access_token"]

    # User A creates a list and a todo in it
    list_id = client.post("/lists", json={"name": "A's list"}, headers={"Authorization": f"Bearer {token_a}"}).json()["id"]
    client.post("/todos", json={"title": "A's private todo", "list_id": list_id}, headers={"Authorization": f"Bearer {token_a}"})

    # User B should not see user A's todos
    todos_b = client.get("/todos", headers={"Authorization": f"Bearer {token_b}"}).json()
    assert not any(t["title"] == "A's private todo" for t in todos_b)
