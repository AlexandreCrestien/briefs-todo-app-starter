"""SQLAlchemy ORM models."""

import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.sql import func

from database import Base


class User(Base):
    """Application user with optional avatar."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    avatar_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class TodoList(Base):
    """A named list of todos owned by a user, shareable with other users."""

    __tablename__ = "todo_lists"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ListMember(Base):
    """Membership record linking a user to a TodoList with a role."""

    __tablename__ = "list_members"

    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("todo_lists.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String(10), nullable=False)  # 'viewer' | 'editor'

    __table_args__ = (UniqueConstraint("list_id", "user_id", name="uq_list_member"),)


class ListInvitation(Base):
    """Pending invitation for a user to join a TodoList."""

    __tablename__ = "list_invitations"

    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("todo_lists.id"), nullable=False)
    invitee_email = Column(String(255), nullable=False)
    token = Column(String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    role = Column(String(10), nullable=False)
    status = Column(String(10), nullable=False, default="pending")  # pending|accepted|expired
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Todo(Base):
    """Represents a to-do task in the database."""

    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(String(500), nullable=True)
    completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    parent_id = Column(Integer, ForeignKey("todos.id"), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    progress = Column(Integer, default=0, nullable=False)
    deadline = Column(DateTime(timezone=True), nullable=True)
    recurrence = Column(String(10), nullable=False, default="none")
    list_id = Column(Integer, ForeignKey("todo_lists.id"), nullable=True, index=True)


class TodoDependency(Base):
    """Tracks which todo blocks which other todo."""

    __tablename__ = "todo_dependencies"

    id = Column(Integer, primary_key=True, index=True)
    blocker_id = Column(Integer, ForeignKey("todos.id"), nullable=False)
    blocked_id = Column(Integer, ForeignKey("todos.id"), nullable=False)

    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id", name="uq_dep_pair"),)
