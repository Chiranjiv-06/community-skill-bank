"""
app/utils/security.py

Canonical authentication and authorization utilities for Community Skill Bank.

- Password hashing with bcrypt
- JWT token creation and decoding (without insecure production fallback secrets)
- Single-use WebSocket connection ticket registry (avoids passing JWTs in URLs)
- Password reset token hashing helper
- get_current_user() — FastAPI dependency for all protected routes
- get_current_admin() — shortcut dependency for admin-only routes
- require_role() — factory for role-based guards
"""

import hashlib
import os
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
import bcrypt
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.user import User

_REPO_ROOT_ENV = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env")
)
load_dotenv(_REPO_ROOT_ENV)
load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ENVIRONMENT = os.getenv("ENVIRONMENT", os.getenv("APP_ENV", "development")).strip().lower()
_KNOWN_WEAK_SECRETS = {
    "",
    "your-secret-key-here",
    "fallback-secret-key-change-in-production",
    "changeme",
    "secret",
}

_raw_secret = os.getenv("SECRET_KEY", "").strip()
if _raw_secret in _KNOWN_WEAK_SECRETS or len(_raw_secret) < 16:
    if ENVIRONMENT == "production":
        raise RuntimeError(
            "SECRET_KEY environment variable must be set to a strong secret (>=32 chars) in production."
        )
    # Ephemeral per-process CSPRNG secret for unconfigured local/test runs
    SECRET_KEY = secrets.token_urlsafe(48)
else:
    SECRET_KEY = _raw_secret

ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


# ---------------------------------------------------------------------------
# Password hashing (Direct bcrypt implementation compatible with Python 3.11-3.13)
# ---------------------------------------------------------------------------

def _to_bcrypt_bytes(password: str) -> bytes:
    """
    Encode password string to UTF-8 bytes and deliberately enforce
    the 72-byte architectural limit of bcrypt.
    """
    if isinstance(password, bytes):
        raw = password
    else:
        raw = str(password).encode("utf-8")
    return raw[:72]


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    if not password:
        raise ValueError("Password cannot be empty")
    pw_bytes = _to_bcrypt_bytes(password)
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        pw_bytes = _to_bcrypt_bytes(plain_password)
        hash_bytes = str(hashed_password).strip().encode("utf-8")
        return bcrypt.checkpw(pw_bytes, hash_bytes)
    except Exception:
        return False


def hash_reset_token(raw_token: str) -> str:
    """Hash a raw password reset token using SHA-256 for storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class _BcryptContextShim:
    """Backward compatibility shim for legacy pwd_context references."""
    @staticmethod
    def hash(secret: str) -> str:
        return hash_password(secret)

    @staticmethod
    def verify(secret: str, hash: str) -> bool:
        return verify_password(secret, hash)


pwd_context = _BcryptContextShim()


# ---------------------------------------------------------------------------
# JWT token creation
# ---------------------------------------------------------------------------

def create_access_token(data: dict) -> str:
    """
    Create a signed JWT access token.

    Expected data keys:
        sub   (str)  — user ID as string
        email (str)  — user email
        role  (str)  — user role
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ---------------------------------------------------------------------------
# Short-lived, single-use WebSocket connection tickets
# ---------------------------------------------------------------------------

class WebSocketTicketStore:
    """In-memory single-use expiring ticket store for WebSocket handshakes."""

    def __init__(self, ttl_seconds: int = 30) -> None:
        self._ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._tickets: Dict[str, Tuple[int, float]] = {}

    def issue(self, user_id: int) -> str:
        ticket = secrets.token_urlsafe(32)
        expires_at = time.monotonic() + self._ttl_seconds
        now = time.monotonic()
        with self._lock:
            # Opportunistic cleanup of expired tickets
            expired = [k for k, (_, exp) in self._tickets.items() if exp <= now]
            for k in expired:
                del self._tickets[k]
            self._tickets[ticket] = (user_id, expires_at)
        return ticket

    def consume(self, ticket: str) -> Optional[int]:
        if not ticket:
            return None
        now = time.monotonic()
        with self._lock:
            entry = self._tickets.pop(ticket, None)
        if not entry:
            return None
        user_id, expires_at = entry
        if expires_at < now:
            return None
        return user_id


ws_ticket_store = WebSocketTicketStore(ttl_seconds=30)


# ---------------------------------------------------------------------------
# HTTP Bearer scheme
# ---------------------------------------------------------------------------

security = HTTPBearer()


# ---------------------------------------------------------------------------
# Auth dependencies
# ---------------------------------------------------------------------------

def _load_active_user_by_id(user_id_raw: Optional[str], db: Session) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if user_id_raw is None:
        raise credentials_exception
    try:
        user_id_int = int(user_id_raw)
    except (TypeError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id_int).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )

    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """
    FastAPI dependency — validates Bearer token and returns the current User.
    Raises HTTP 401 if token is missing, invalid, or expired.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
    except JWTError:
        raise credentials_exception

    return _load_active_user_by_id(user_id, db)


def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    FastAPI dependency — same as get_current_user but also enforces admin role.
    Raises HTTP 403 if the user is not an admin.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


def require_role(*allowed_roles: str):
    """
    Factory that returns a FastAPI dependency enforcing one of the allowed roles.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access restricted. Allowed roles: {', '.join(allowed_roles)}",
            )
        return current_user
    return role_checker


def get_user_from_jwt_token(token: str, db: Session) -> User:
    """
    Validate a raw JWT access token and return the authenticated User.
    Raises HTTPException(401) on invalid/expired/missing token.
    Raises HTTPException(403) on inactive user accounts.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
    except JWTError:
        raise credentials_exception

    return _load_active_user_by_id(user_id, db)
