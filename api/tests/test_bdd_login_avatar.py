"""BDD step definitions for the login/avatar feature."""

import os
import tempfile

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import main as app_module

scenarios("features/login_avatar.feature")

_TEST_PWD = "Passw0rd!"


# ── Given ─────────────────────────────────────────────────────────────────────

@given(parsers.parse('a new user registers with email "{email}"'))
def new_user_registers(client, context, email):
    """Register a new user and store credentials in context."""
    context["email"] = email
    context["pwd"] = _TEST_PWD
    r = client.post("/auth/register", json={"email": email, "password": _TEST_PWD})
    assert r.status_code == 201, f"Registration failed: {r.text}"
    context["user"] = r.json()


@given("the newly registered user is authenticated")
def newly_registered_authenticates(client, context):
    """Login right after registration."""
    r = client.post(
        "/auth/login",
        json={"email": context["email"], "password": context["pwd"]},
    )
    assert r.status_code == 200
    context["token"] = r.json()["access_token"]
    context["auth_headers"] = {"Authorization": f"Bearer {context['token']}"}


@given(parsers.parse('a registered user with email "{email}"'))
def registered_user(client, context, email):
    context["email"] = email
    context["pwd"] = _TEST_PWD
    r = client.post("/auth/register", json={"email": email, "password": _TEST_PWD})
    assert r.status_code == 201, f"Pre-condition failed: {r.text}"
    context["user"] = r.json()


@given("the user is authenticated")
def authenticate(client, context):
    r = client.post(
        "/auth/login",
        json={"email": context["email"], "password": context["pwd"]},
    )
    assert r.status_code == 200
    context["token"] = r.json()["access_token"]
    context["auth_headers"] = {"Authorization": f"Bearer {context['token']}"}


# ── When ──────────────────────────────────────────────────────────────────────

@when("the user logs in with correct credentials")
def login_correct(client, context):
    context["response"] = client.post(
        "/auth/login",
        json={"email": context["email"], "password": context["pwd"]},
    )


@when("the user logs in with wrong credentials")
def login_wrong(client, context):
    context["response"] = client.post(
        "/auth/login",
        json={"email": context["email"], "password": "wrong-password"},
    )


@when("the user logs out")
def do_logout(client, context):
    context["response"] = client.post(
        "/auth/logout",
        headers=context.get("auth_headers", {}),
    )


@when("the user uploads an avatar image")
def upload_avatar(client, context):
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False, dir=app_module.AVATAR_DIR) as f:
        f.write(b"fake-image-bytes")
        context["_tmp_avatar"] = f.name

    context["response"] = client.post(
        "/users/me/avatar",
        files={"file": ("avatar.jpg", b"fake-image-bytes", "image/jpeg")},
        headers=context.get("auth_headers", {}),
    )
    # keep user info updated with avatar
    if context["response"].status_code == 200:
        context["user"] = context["response"].json()


@when("the user creates a todo assigned to themselves")
def create_assigned_todo(client, context):
    user_id = context["user"]["id"]
    context["response"] = client.post(
        "/todos",
        json={"title": "My task", "assigned_to": user_id},
    )


# ── Then ──────────────────────────────────────────────────────────────────────

@then(parsers.parse("the login succeeds with status {code:d}"))
def check_login_status(context, code):
    assert context["response"].status_code == code, context["response"].text


@then("the response contains an access token")
def check_token_present(context):
    data = context["response"].json()
    assert "access_token" in data
    assert len(data["access_token"]) > 10


@then(parsers.parse("the login is rejected with status {code:d}"))
def check_rejected(context, code):
    assert context["response"].status_code == code, context["response"].text


@then(parsers.parse("the registration succeeds with status {code:d}"))
def check_register_status(context, code):
    assert context["response"].status_code == code, context["response"].text


@then("the logout response is 200")
def check_logout_ok(context):
    assert context["response"].status_code == 200, context["response"].text
    assert context["response"].json().get("message") == "logged out"


@then("the user profile contains an avatar url")
def check_avatar_url(context):
    assert context["response"].status_code == 200, context["response"].text
    data = context["response"].json()
    assert data.get("avatar_url") is not None


@then("the todo response includes the assigned user avatar url")
def check_todo_has_avatar(context):
    assert context["response"].status_code == 201, context["response"].text
    data = context["response"].json()
    assert data.get("assigned_user") is not None
    assert data["assigned_user"].get("avatar_url") is not None


# cleanup temp files created during avatar upload
@pytest.fixture(autouse=True)
def cleanup_tmp(context):
    yield
    tmp = context.get("_tmp_avatar")
    if tmp and os.path.exists(tmp):
        os.unlink(tmp)
