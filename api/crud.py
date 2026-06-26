"""CRUD operations for Todo, User, and dependency models."""

import uuid
from datetime import datetime, timedelta, timezone

from dateutil.relativedelta import relativedelta
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import ListInvitation, ListMember, Todo, TodoDependency, TodoList, User
from schemas import DependencyCreate, InvitationCreate, TodoCreate, TodoListCreate, TodoUpdate, UserCreate


# ── User ──────────────────────────────────────────────────────────────────────

def get_user(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, data: UserCreate, password_hash: str) -> User:
    user = User(email=data.email, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def set_user_avatar(db: Session, user_id: int, avatar_path: str) -> User | None:
    user = get_user(db, user_id)
    if not user:
        return None
    user.avatar_path = avatar_path
    db.commit()
    db.refresh(user)
    return user


# ── TodoList ──────────────────────────────────────────────────────────────────

def create_list(db: Session, data: TodoListCreate, owner_id: int) -> TodoList:
    lst = TodoList(name=data.name, owner_id=owner_id)
    db.add(lst)
    db.commit()
    db.refresh(lst)
    return lst


def get_list(db: Session, list_id: int) -> TodoList | None:
    return db.query(TodoList).filter(TodoList.id == list_id).first()


def get_lists_for_user(db: Session, user_id: int) -> list[dict]:
    owned = db.query(TodoList).filter(TodoList.owner_id == user_id).all()
    memberships = db.query(ListMember).filter(ListMember.user_id == user_id).all()
    member_list_ids = {m.list_id for m in memberships}
    shared = db.query(TodoList).filter(TodoList.id.in_(member_list_ids)).all() if member_list_ids else []

    result = []
    for lst in owned:
        count = db.query(ListMember).filter(ListMember.list_id == lst.id).count()
        result.append({"list": lst, "role": "owner", "member_count": count})
    for lst in shared:
        member = next((m for m in memberships if m.list_id == lst.id), None)
        count = db.query(ListMember).filter(ListMember.list_id == lst.id).count()
        result.append({"list": lst, "role": member.role if member else "viewer", "member_count": count})
    return result


def delete_list(db: Session, list_id: int, owner_id: int) -> bool:
    lst = db.query(TodoList).filter(TodoList.id == list_id, TodoList.owner_id == owner_id).first()
    if not lst:
        return False
    db.query(Todo).filter(Todo.list_id == list_id).update({"list_id": None})
    db.query(ListMember).filter(ListMember.list_id == list_id).delete()
    db.query(ListInvitation).filter(ListInvitation.list_id == list_id).delete()
    db.delete(lst)
    db.commit()
    return True


def get_user_role_in_list(db: Session, list_id: int, user_id: int) -> str | None:
    lst = db.query(TodoList).filter(TodoList.id == list_id).first()
    if not lst:
        return None
    if lst.owner_id == user_id:
        return "owner"
    member = db.query(ListMember).filter(
        ListMember.list_id == list_id, ListMember.user_id == user_id
    ).first()
    return member.role if member else None


# ── ListMember ────────────────────────────────────────────────────────────────

def add_member(db: Session, list_id: int, user_id: int, role: str) -> ListMember:
    member = ListMember(list_id=list_id, user_id=user_id, role=role)
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def remove_member(db: Session, list_id: int, user_id: int) -> bool:
    member = db.query(ListMember).filter(
        ListMember.list_id == list_id, ListMember.user_id == user_id
    ).first()
    if not member:
        return False
    db.delete(member)
    db.commit()
    return True


def get_members(db: Session, list_id: int) -> list[ListMember]:
    return db.query(ListMember).filter(ListMember.list_id == list_id).all()


def is_existing_member(db: Session, list_id: int, email: str) -> bool:
    user = get_user_by_email(db, email)
    if not user:
        return False
    return db.query(ListMember).filter(
        ListMember.list_id == list_id, ListMember.user_id == user.id
    ).first() is not None


# ── ListInvitation ────────────────────────────────────────────────────────────

def create_invitation(db: Session, list_id: int, data: InvitationCreate) -> ListInvitation:
    token = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    inv = ListInvitation(
        list_id=list_id,
        invitee_email=data.email,
        token=token,
        role=data.role,
        status="pending",
        expires_at=expires_at,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def get_invitation_by_token(db: Session, token: str) -> ListInvitation | None:
    return db.query(ListInvitation).filter(ListInvitation.token == token).first()


def accept_invitation(db: Session, token: str, current_user_id: int) -> ListInvitation | None:
    inv = get_invitation_by_token(db, token)
    if not inv:
        return None
    if inv.status != "pending":
        return inv
    now = datetime.now(timezone.utc)
    if inv.expires_at.replace(tzinfo=timezone.utc) < now:
        inv.status = "expired"
        db.commit()
        return inv
    user = get_user(db, current_user_id)
    if not user or user.email != inv.invitee_email:
        return None
    add_member(db, inv.list_id, current_user_id, inv.role)
    inv.status = "accepted"
    db.commit()
    db.refresh(inv)
    return inv


# ── Todo ──────────────────────────────────────────────────────────────────────

def get_todos(db: Session, user_id: int | None = None) -> list[Todo]:
    base = db.query(Todo).filter(Todo.parent_id.is_(None))
    if user_id is not None:
        # Todos without a list are public; todos in a list require membership
        member_list_ids = [
            m.list_id for m in db.query(ListMember).filter(ListMember.user_id == user_id).all()
        ]
        owned_list_ids = [
            lst.id for lst in db.query(TodoList).filter(TodoList.owner_id == user_id).all()
        ]
        accessible_list_ids = list(set(member_list_ids + owned_list_ids))
        base = base.filter(
            or_(
                Todo.list_id.is_(None),
                Todo.list_id.in_(accessible_list_ids) if accessible_list_ids else False,
            )
        )
    return base.order_by(Todo.created_at.desc()).all()


def get_todo(db: Session, todo_id: int) -> Todo | None:
    return db.query(Todo).filter(Todo.id == todo_id).first()


def create_todo(db: Session, todo: TodoCreate) -> Todo:
    db_todo = Todo(
        title=todo.title,
        description=todo.description,
        completed=todo.completed,
        parent_id=todo.parent_id,
        assigned_to=todo.assigned_to,
        deadline=todo.deadline,
        recurrence=todo.recurrence,
        list_id=todo.list_id,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo


_RECURRENCE_DELTA = {
    "daily": relativedelta(days=1),
    "weekly": relativedelta(weeks=1),
    "monthly": relativedelta(months=1),
}


def update_todo(db: Session, todo_id: int, todo: TodoUpdate) -> Todo | None:
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        return None
    updates = todo.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(db_todo, key, value)
    db.commit()
    db.refresh(db_todo)
    if "completed" in updates and db_todo.parent_id:
        _recalculate_progress(db, db_todo.parent_id)
    if (
        updates.get("completed") is True
        and db_todo.recurrence != "none"
        and db_todo.deadline is not None
    ):
        delta = _RECURRENCE_DELTA[db_todo.recurrence]
        next_deadline = db_todo.deadline + delta
        next_todo = Todo(
            title=db_todo.title,
            description=db_todo.description,
            completed=False,
            parent_id=db_todo.parent_id,
            assigned_to=db_todo.assigned_to,
            deadline=next_deadline,
            recurrence=db_todo.recurrence,
        )
        db.add(next_todo)
        db.commit()
    return db_todo


def delete_todo(db: Session, todo_id: int) -> bool:
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        return False
    db.delete(db_todo)
    db.commit()
    return True


# ── Subtasks ──────────────────────────────────────────────────────────────────

def get_subtasks(db: Session, parent_id: int) -> list[Todo]:
    return db.query(Todo).filter(Todo.parent_id == parent_id).order_by(Todo.created_at).all()


def create_subtask(db: Session, parent_id: int, todo: TodoCreate) -> Todo:
    db_todo = Todo(
        title=todo.title,
        description=todo.description,
        completed=todo.completed,
        parent_id=parent_id,
        assigned_to=todo.assigned_to,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    _recalculate_progress(db, parent_id)
    return db_todo


def _recalculate_progress(db: Session, parent_id: int) -> None:
    subtasks = get_subtasks(db, parent_id)
    if not subtasks:
        return
    total = len(subtasks)
    done = sum(1 for s in subtasks if s.completed)
    progress = round(done * 100 / total)
    parent = get_todo(db, parent_id)
    if not parent:
        return
    parent.progress = progress
    parent.completed = progress == 100
    db.commit()


# ── Dependencies ──────────────────────────────────────────────────────────────

def add_dependency(db: Session, blocked_id: int, data: DependencyCreate) -> TodoDependency:
    dep = TodoDependency(blocker_id=data.blocker_id, blocked_id=blocked_id)
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return dep


def remove_dependency(db: Session, dep_id: int) -> bool:
    dep = db.query(TodoDependency).filter(TodoDependency.id == dep_id).first()
    if not dep:
        return False
    db.delete(dep)
    db.commit()
    return True


def get_dependency_info(db: Session, todo_id: int) -> dict[str, list[Todo]]:
    blocker_ids = [
        r.blocker_id
        for r in db.query(TodoDependency).filter(TodoDependency.blocked_id == todo_id).all()
    ]
    blocked_ids = [
        r.blocked_id
        for r in db.query(TodoDependency).filter(TodoDependency.blocker_id == todo_id).all()
    ]
    blockers = db.query(Todo).filter(Todo.id.in_(blocker_ids)).all() if blocker_ids else []
    blocking = db.query(Todo).filter(Todo.id.in_(blocked_ids)).all() if blocked_ids else []
    return {"blockers": blockers, "blocking": blocking}
