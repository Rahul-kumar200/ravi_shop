from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from jose import JWTError, jwt

from config import settings

# Static demo users — replace with MongoDB + hashed passwords in production
DEMO_USERS: dict[str, dict[str, Any]] = {
    "admin": {"password": "admin123", "role": "admin"},
    "viewer": {"password": "viewer123", "role": "viewer"},
}


def verify_password(plain: str, expected: str) -> bool:
    return plain == expected


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
