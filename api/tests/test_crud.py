"""Unit tests for the CRUD layer (no HTTP)."""

from datetime import datetime, timezone

import crud
from schemas import TodoCreate, TodoUpdate


def test_create_and_get_todo(db_session):
    todo = crud.create_todo(db_session, TodoCreate(title="Buy milk"))

    assert todo.id is not None
    assert todo.title == "Buy milk"
    assert todo.completed is False

    fetched = crud.get_todo(db_session, todo.id)
    assert fetched is not None
    assert fetched.id == todo.id


def test_get_todo_returns_none_when_missing(db_session):
    assert crud.get_todo(db_session, 9999) is None


def test_list_todos_returns_all(db_session):
    crud.create_todo(db_session, TodoCreate(title="first"))
    crud.create_todo(db_session, TodoCreate(title="second"))

    todos = crud.get_todos(db_session)

    assert len(todos) == 2
    assert {t.title for t in todos} == {"first", "second"}


def test_update_todo_only_changes_provided_fields(db_session):
    todo = crud.create_todo(
        db_session,
        TodoCreate(title="Original", description="keep me"),
    )

    updated = crud.update_todo(
        db_session,
        todo.id,
        TodoUpdate(completed=True),
    )

    assert updated is not None
    assert updated.completed is True
    assert updated.title == "Original"
    assert updated.description == "keep me"


def test_update_todo_returns_none_when_missing(db_session):
    assert crud.update_todo(db_session, 9999, TodoUpdate(title="x")) is None


def test_delete_todo(db_session):
    todo = crud.create_todo(db_session, TodoCreate(title="Drop me"))

    assert crud.delete_todo(db_session, todo.id) is True
    assert crud.get_todo(db_session, todo.id) is None


def test_delete_todo_returns_false_when_missing(db_session):
    assert crud.delete_todo(db_session, 9999) is False


# ── Deadline & Recurrence ─────────────────────────────────────────────────────



def test_create_todo_with_deadline_and_recurrence(db_session):
    deadline = datetime(2026, 7, 4, 18, 0, 0, tzinfo=timezone.utc)
    todo = crud.create_todo(
        db_session,
        TodoCreate(title="Weekly report", deadline=deadline, recurrence="weekly"),
    )
    assert todo.deadline == deadline.replace(tzinfo=None)
    assert todo.recurrence == "weekly"


def test_update_todo_sets_deadline(db_session):
    todo = crud.create_todo(db_session, TodoCreate(title="No deadline"))
    deadline = datetime(2026, 12, 31, 23, 59, 0, tzinfo=timezone.utc)
    updated = crud.update_todo(db_session, todo.id, TodoUpdate(deadline=deadline))
    assert updated is not None
    assert updated.deadline == deadline.replace(tzinfo=None)


def test_complete_daily_todo_creates_next_occurrence(db_session):
    deadline = datetime(2026, 7, 1, 9, 0, 0, tzinfo=timezone.utc)
    todo = crud.create_todo(
        db_session,
        TodoCreate(title="Daily standup", deadline=deadline, recurrence="daily"),
    )
    crud.update_todo(db_session, todo.id, TodoUpdate(completed=True))
    todos = crud.get_todos(db_session)
    standups = [t for t in todos if t.title == "Daily standup"]
    assert len(standups) == 2
    next_todo = next(t for t in standups if not t.completed)
    assert next_todo.deadline.day == 2


def test_complete_weekly_todo_creates_next_occurrence(db_session):
    deadline = datetime(2026, 7, 1, 9, 0, 0, tzinfo=timezone.utc)
    todo = crud.create_todo(
        db_session,
        TodoCreate(title="Weekly sync", deadline=deadline, recurrence="weekly"),
    )
    crud.update_todo(db_session, todo.id, TodoUpdate(completed=True))
    todos = crud.get_todos(db_session)
    syncs = [t for t in todos if t.title == "Weekly sync"]
    assert len(syncs) == 2
    next_todo = next(t for t in syncs if not t.completed)
    assert next_todo.deadline.day == 8


def test_complete_monthly_todo_creates_next_occurrence(db_session):
    deadline = datetime(2026, 7, 1, 9, 0, 0, tzinfo=timezone.utc)
    todo = crud.create_todo(
        db_session,
        TodoCreate(title="Monthly review", deadline=deadline, recurrence="monthly"),
    )
    crud.update_todo(db_session, todo.id, TodoUpdate(completed=True))
    todos = crud.get_todos(db_session)
    reviews = [t for t in todos if t.title == "Monthly review"]
    assert len(reviews) == 2
    next_todo = next(t for t in reviews if not t.completed)
    assert next_todo.deadline.month == 8


def test_complete_todo_without_recurrence_no_duplicate(db_session):
    todo = crud.create_todo(db_session, TodoCreate(title="One-shot task"))
    crud.update_todo(db_session, todo.id, TodoUpdate(completed=True))
    todos = crud.get_todos(db_session)
    assert len([t for t in todos if t.title == "One-shot task"]) == 1
