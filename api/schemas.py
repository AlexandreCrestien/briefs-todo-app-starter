"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator


class UserCreate(BaseModel):
    """Schema for registering a new user."""

    email: EmailStr
    pwd: str = Field(..., min_length=6, alias="password")

    model_config = {"populate_by_name": True}


class UserResponse(BaseModel):
    """Schema for user responses."""

    id: int
    email: str
    avatar_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"


class TodoBase(BaseModel):
    """Shared fields for todo operations."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=500)
    completed: bool = False


class TodoListCreate(BaseModel):
    """Schema for creating a new shared list."""

    name: str = Field(..., min_length=1, max_length=200)


class TodoListResponse(BaseModel):
    """Schema for shared list responses."""

    id: int
    name: str
    owner_id: int
    member_count: int = 0
    role: str = "owner"
    created_at: datetime

    model_config = {"from_attributes": True}


class ListMemberResponse(BaseModel):
    """Schema for list member responses."""

    id: int
    list_id: int
    user_id: int
    role: str
    user: UserResponse | None = None

    model_config = {"from_attributes": True}


class InvitationCreate(BaseModel):
    """Schema for inviting a user to a list."""

    email: EmailStr
    role: Literal["viewer", "editor"]


class InvitationResponse(BaseModel):
    """Schema for invitation responses."""

    id: int
    invitation_token: str
    invitee_email: str
    role: str
    status: str
    expires_at: datetime

    model_config = {"from_attributes": True}


class TodoCreate(TodoBase):
    """Schema for creating a new todo."""

    parent_id: int | None = None
    assigned_to: int | None = None
    deadline: datetime | None = None
    recurrence: Literal["none", "daily", "weekly", "monthly"] = "none"
    list_id: int | None = None

    @model_validator(mode="after")
    def recurrence_requires_deadline(self) -> "TodoCreate":
        if self.recurrence != "none" and self.deadline is None:
            raise ValueError("recurrence requires a deadline to be set")
        return self


class TodoUpdate(BaseModel):
    """Schema for updating an existing todo. All fields optional."""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=500)
    completed: bool | None = None
    assigned_to: int | None = None
    deadline: datetime | None = None
    recurrence: Literal["none", "daily", "weekly", "monthly"] | None = None

    @model_validator(mode="after")
    def recurrence_requires_deadline(self) -> "TodoUpdate":
        if self.recurrence is not None and self.recurrence != "none" and self.deadline is None:
            raise ValueError("recurrence requires a deadline to be set")
        return self


class DependencyCreate(BaseModel):
    """Schema for creating a todo dependency."""

    blocker_id: int


class DependencyResponse(BaseModel):
    """Schema for dependency responses."""

    id: int
    blocker_id: int
    blocked_id: int

    model_config = {"from_attributes": True}


class TodoResponse(TodoBase):
    """Schema for todo responses including database-generated fields."""

    id: int
    created_at: datetime
    updated_at: datetime | None = None
    parent_id: int | None = None
    assigned_to: int | None = None
    progress: int = 0
    assigned_user: UserResponse | None = None
    deadline: datetime | None = None
    recurrence: Literal["none", "daily", "weekly", "monthly"] = "none"
    list_id: int | None = None

    model_config = {"from_attributes": True}
