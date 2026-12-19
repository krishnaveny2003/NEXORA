from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from config import get_settings
from models.auth_enums import Department, Role

bearer_scheme = HTTPBearer()


@dataclass(frozen=True)
class AuthContext:
    """Claims extracted from a valid auth-service JWT."""

    user_id: UUID
    department: Department
    role: Role


def get_auth_context(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> AuthContext:
    """Decode the Bearer JWT and return department/role for RBAC checks."""
    settings = get_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = payload.get("sub")
        department = payload.get("department")
        role = payload.get("role")
        if user_id is None or department is None or role is None:
            raise credentials_exception
        return AuthContext(
            user_id=UUID(user_id),
            department=Department(department),
            role=Role(role),
        )
    except (JWTError, ValueError) as exc:
        raise credentials_exception from exc
