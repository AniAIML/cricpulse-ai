from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 150_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash.startswith("pbkdf2_sha256$"):
        return False
    _, salt, expected = stored_hash.split("$", 2)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 150_000).hex()
    return hmac.compare_digest(actual, expected)


def create_access_token(subject: str, role: str = "USER", extra: dict[str, Any] | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {"sub": subject, "role": role, "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    # Support both local CricPulse JWTs and Supabase Auth JWTs when configured
    secrets_to_try = [settings.jwt_secret_key]
    if settings.supabase_jwt_secret:
        secrets_to_try.insert(0, settings.supabase_jwt_secret)

    last_exc: Exception | None = None
    for secret in secrets_to_try:
        try:
            return jwt.decode(token, secret, algorithms=[settings.jwt_algorithm], options={"verify_aud": False})
        except JWTError as exc:
            last_exc = exc
            continue
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=f"Invalid or expired authentication token ({last_exc})",
    )


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.entities import User

    if not creds or not creds.credentials:
        return None
    try:
        payload = decode_token(creds.credentials)
    except HTTPException:
        return None

    uid = payload.get("sub")
    if not uid:
        return None
    user = db.query(User).filter((User.id == uid) | (User.supabase_uid == uid)).first()
    if user and user.is_active:
        return user
    return None


def get_current_user(user=Depends(get_optional_user)):
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    return user


def require_admin(user=Depends(get_current_user)):
    if user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")
    return user
