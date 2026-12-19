from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
import bcrypt
from sqlalchemy.orm import Session

from config import get_settings
from db.session import get_db
from models import orm
from models.orm import Role

bearer_scheme = HTTPBearer()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password for storage (bcrypt)."""
    return bcrypt.hashpw(plain_password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Return True if plaintext matches the stored hash."""
    return bcrypt.checkpw(plain_password.encode(), password_hash.encode())


def create_access_token(user: orm.User) -> str:
    """Build a signed JWT including department and role for downstream RBAC."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(user.user_id),
        "department": user.department.value,
        "role": user.role.value,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _credentials_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _user_from_token(token: str, db: Session, *, verify_expiration: bool) -> orm.User:
    """Decode JWT and load user; optionally allow expired tokens (refresh only)."""
    settings = get_settings()
    credentials_exception = _credentials_exception()
    options = {} if verify_expiration else {"verify_exp": False}
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options=options,
        )
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc

    user = db.query(orm.User).filter(orm.User.user_id == UUID(user_id)).first()
    if user is None:
        raise credentials_exception
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> orm.User:
    """Resolve the authenticated user from a Bearer JWT."""
    return _user_from_token(credentials.credentials, db, verify_expiration=True)


def get_user_for_refresh(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> orm.User:
    """Load user from JWT even when exp has passed (signature must still be valid)."""
    return _user_from_token(credentials.credentials, db, verify_expiration=False)


def require_admin(current_user: orm.User = Depends(get_current_user)) -> orm.User:
    """Allow only users with the admin role."""
    if current_user.role != Role.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return current_user
