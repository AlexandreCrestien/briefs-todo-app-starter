"""FastAPI application entry point."""

import logging
import os
import sys
import time
import uuid

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pythonjsonlogger import jsonlogger
from sqlalchemy import text
from sqlalchemy.orm import Session

import crud
import schemas
from auth import (
    create_access_token,
    get_current_user_id,
    hash_password,
    require_current_user_id,
    verify_password,
)
from database import Base, engine, get_db
from models import ListInvitation, ListMember, TodoList, User  # noqa: F401 – ensures tables are registered with Base

AVATAR_DIR = os.getenv("AVATAR_DIR", os.path.join(os.path.dirname(__file__), "avatars"))
os.makedirs(AVATAR_DIR, exist_ok=True)


def _setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


_setup_logging()
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="To-Do API",
    description="REST API for managing to-do tasks",
    version="0.1.0",
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "http_request",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


# ── Helpers ───────────────────────────────────────────────────────────────────

def _user_response(user: User) -> schemas.UserResponse:
    return schemas.UserResponse(
        id=user.id,
        email=user.email,
        avatar_url=f"/users/{user.id}/avatar" if user.avatar_path else None,
        created_at=user.created_at,
    )


def _todo_response(db: Session, db_todo) -> schemas.TodoResponse:
    assigned_user = None
    if db_todo.assigned_to:
        u = crud.get_user(db, db_todo.assigned_to)
        if u:
            assigned_user = _user_response(u)
    return schemas.TodoResponse(
        id=db_todo.id,
        title=db_todo.title,
        description=db_todo.description,
        completed=db_todo.completed,
        created_at=db_todo.created_at,
        updated_at=db_todo.updated_at,
        parent_id=db_todo.parent_id,
        assigned_to=db_todo.assigned_to,
        progress=db_todo.progress,
        assigned_user=assigned_user,
        deadline=db_todo.deadline,
        recurrence=db_todo.recurrence,
        list_id=db_todo.list_id,
    )


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["monitoring"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "database": "ok"}


# ── Auth ──────────────────────────────────────────────────────────────────────

@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201, tags=["auth"])
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, data.email):
        raise HTTPException(status_code=409, detail="Email already registered")
    user = crud.create_user(db, data, hash_password(data.pwd))
    return _user_response(user)


@app.post("/auth/logout", tags=["auth"])
def logout():
    """Stateless logout — client discards the JWT."""
    return {"message": "logged out"}


@app.post("/auth/login", response_model=schemas.TokenResponse, tags=["auth"])
def login(data: schemas.UserCreate, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, data.email)
    if not user or not verify_password(data.pwd, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return schemas.TokenResponse(access_token=create_access_token(user.id))


@app.get("/users/me", response_model=schemas.UserResponse, tags=["users"])
def get_me(user_id: int = Depends(require_current_user_id), db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_response(user)


@app.post("/users/me/avatar", response_model=schemas.UserResponse, tags=["users"])
async def upload_avatar(
    file: UploadFile = File(...),
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1] or ".jpg"
    filename = f"{user_id}_{uuid.uuid4().hex}{ext}"
    dest = os.path.join(AVATAR_DIR, filename)
    content = await file.read()
    with open(dest, "wb") as f:
        f.write(content)
    user = crud.set_user_avatar(db, user_id, dest)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_response(user)


@app.get("/users/{user_id}/avatar", tags=["users"])
def get_avatar(user_id: int, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user or not user.avatar_path:
        raise HTTPException(status_code=404, detail="Avatar not found")
    if not os.path.exists(user.avatar_path):
        raise HTTPException(status_code=404, detail="Avatar file missing")
    return FileResponse(user.avatar_path)


# ── Todos ─────────────────────────────────────────────────────────────────────

@app.get("/todos", response_model=list[schemas.TodoResponse])
def list_todos(
    user_id: int | None = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return [_todo_response(db, t) for t in crud.get_todos(db, user_id=user_id)]


@app.get("/todos/{todo_id}", response_model=schemas.TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = crud.get_todo(db, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return _todo_response(db, todo)


@app.post("/todos", response_model=schemas.TodoResponse, status_code=201)
def create_todo(todo: schemas.TodoCreate, db: Session = Depends(get_db)):
    return _todo_response(db, crud.create_todo(db, todo))


@app.put("/todos/{todo_id}", response_model=schemas.TodoResponse)
def update_todo(todo_id: int, todo: schemas.TodoUpdate, db: Session = Depends(get_db)):
    updated = crud.update_todo(db, todo_id, todo)
    if not updated:
        raise HTTPException(status_code=404, detail="Todo not found")
    return _todo_response(db, updated)


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    if not crud.delete_todo(db, todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")


# ── Subtasks ──────────────────────────────────────────────────────────────────

@app.get("/todos/{todo_id}/subtasks", response_model=list[schemas.TodoResponse])
def list_subtasks(todo_id: int, db: Session = Depends(get_db)):
    if not crud.get_todo(db, todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")
    return [_todo_response(db, s) for s in crud.get_subtasks(db, todo_id)]


@app.post("/todos/{todo_id}/subtasks", response_model=schemas.TodoResponse, status_code=201)
def create_subtask(todo_id: int, todo: schemas.TodoCreate, db: Session = Depends(get_db)):
    if not crud.get_todo(db, todo_id):
        raise HTTPException(status_code=404, detail="Parent todo not found")
    return _todo_response(db, crud.create_subtask(db, todo_id, todo))


# ── Dependencies ──────────────────────────────────────────────────────────────

@app.get("/todos/{todo_id}/dependencies")
def get_dependencies(todo_id: int, db: Session = Depends(get_db)):
    if not crud.get_todo(db, todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")
    info = crud.get_dependency_info(db, todo_id)
    return {
        "blockers": [_todo_response(db, t) for t in info["blockers"]],
        "blocking": [_todo_response(db, t) for t in info["blocking"]],
    }


@app.post("/todos/{todo_id}/dependencies", response_model=schemas.DependencyResponse, status_code=201)
def add_dependency(
    todo_id: int,
    data: schemas.DependencyCreate,
    db: Session = Depends(get_db),
):
    if not crud.get_todo(db, todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")
    if not crud.get_todo(db, data.blocker_id):
        raise HTTPException(status_code=404, detail="Blocker todo not found")
    return crud.add_dependency(db, todo_id, data)


@app.delete("/todos/dependencies/{dep_id}", status_code=204)
def remove_dependency(dep_id: int, db: Session = Depends(get_db)):
    if not crud.remove_dependency(db, dep_id):
        raise HTTPException(status_code=404, detail="Dependency not found")

# ── Lists ─────────────────────────────────────────────────────────────────────

@app.post("/lists", response_model=schemas.TodoListResponse, status_code=201, tags=["lists"])
def create_list(
    data: schemas.TodoListCreate,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    lst = crud.create_list(db, data, owner_id=user_id)
    count = 0
    return schemas.TodoListResponse(
        id=lst.id, name=lst.name, owner_id=lst.owner_id,
        member_count=count, role="owner", created_at=lst.created_at,
    )


@app.get("/lists", response_model=list[schemas.TodoListResponse], tags=["lists"])
def get_lists(
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    entries = crud.get_lists_for_user(db, user_id)
    return [
        schemas.TodoListResponse(
            id=e["list"].id, name=e["list"].name, owner_id=e["list"].owner_id,
            member_count=e["member_count"], role=e["role"], created_at=e["list"].created_at,
        )
        for e in entries
    ]


@app.delete("/lists/{list_id}", status_code=204, tags=["lists"])
def delete_list(
    list_id: int,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    if not crud.delete_list(db, list_id, owner_id=user_id):
        raise HTTPException(status_code=403, detail="Not owner or list not found")


# ── List Members & Invitations ─────────────────────────────────────────────────

@app.get("/lists/{list_id}/members", response_model=list[schemas.ListMemberResponse], tags=["lists"])
def get_members(
    list_id: int,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    role = crud.get_user_role_in_list(db, list_id, user_id)
    if not role:
        raise HTTPException(status_code=403, detail="Access denied")
    members = crud.get_members(db, list_id)
    result = []
    for m in members:
        u = crud.get_user(db, m.user_id)
        result.append(schemas.ListMemberResponse(
            id=m.id, list_id=m.list_id, user_id=m.user_id, role=m.role,
            user=_user_response(u) if u else None,
        ))
    return result


@app.delete("/lists/{list_id}/members/me", status_code=204, tags=["lists"])
def leave_list(
    list_id: int,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    if not crud.remove_member(db, list_id, user_id):
        raise HTTPException(status_code=404, detail="Membership not found")


@app.delete("/lists/{list_id}/members/{member_user_id}", status_code=204, tags=["lists"])
def revoke_member(
    list_id: int,
    member_user_id: int,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    role = crud.get_user_role_in_list(db, list_id, user_id)
    if role != "owner":
        raise HTTPException(status_code=403, detail="Only the owner can revoke members")
    if not crud.remove_member(db, list_id, member_user_id):
        raise HTTPException(status_code=404, detail="Membership not found")


@app.post("/lists/{list_id}/invitations", response_model=schemas.InvitationResponse, status_code=201, tags=["lists"])
def create_invitation(
    list_id: int,
    data: schemas.InvitationCreate,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    role = crud.get_user_role_in_list(db, list_id, user_id)
    if role != "owner":
        raise HTTPException(status_code=403, detail="Only the owner can invite members")
    invitee = crud.get_user_by_email(db, data.email)
    if not invitee:
        raise HTTPException(status_code=404, detail="User not found")
    if crud.is_existing_member(db, list_id, data.email):
        raise HTTPException(status_code=409, detail="User is already a member")
    inv = crud.create_invitation(db, list_id, data)
    return schemas.InvitationResponse(
        id=inv.id, invitation_token=inv.token, invitee_email=inv.invitee_email,
        role=inv.role, status=inv.status, expires_at=inv.expires_at,
    )


@app.post("/invitations/{token}/accept", tags=["lists"])
def accept_invitation(
    token: str,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db),
):
    inv = crud.get_invitation_by_token(db, token)
    if not inv:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if inv.status == "accepted":
        raise HTTPException(status_code=409, detail="Invitation already used")
    user = crud.get_user(db, user_id)
    if not user or user.email != inv.invitee_email:
        raise HTTPException(status_code=403, detail="This invitation is not for you")

    from datetime import datetime, timezone
    if inv.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=410, detail="Invitation expired")

    crud.accept_invitation(db, token, user_id)
    lst = crud.get_list(db, inv.list_id)
    return {"list_id": inv.list_id, "role": inv.role, "list_name": lst.name if lst else ""}
