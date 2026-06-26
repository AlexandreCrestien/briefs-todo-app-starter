"""Authentication utilities: password hashing and JWT token management."""

import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

_ALGORITHM = "HS256"
_TOKEN_EXPIRE_MINUTES = 60 * 24
_KEY_ENV = "JWT_SIGNING_KEY"
_KEY_DEFAULT = "dev-key-change-in-production"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def _signing_key() -> str:
    return os.getenv(_KEY_ENV, _KEY_DEFAULT)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        _signing_key(),
        algorithm=_ALGORITHM,
    )


def get_current_user_id(token: str | None = Depends(oauth2_scheme)) -> int | None:
    if not token:
        return None
    try:
        payload = jwt.decode(token, _signing_key(), algorithms=[_ALGORITHM])
        return int(payload["sub"])
    except Exception:
        return None


def require_current_user_id(token: str | None = Depends(oauth2_scheme)) -> int:
    user_id = get_current_user_id(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id
