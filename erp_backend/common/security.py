"""Shared JWT auth context decoding for ERP services."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

bearer_scheme = HTTPBearer()


@dataclass(frozen=True)
class AuthContext:
    """Claims extracted from a valid auth-service JWT."""

    user_id: UUID
    department: str
    role: str


def make_get_auth_context(*, jwt_secret: str, jwt_algorithm: str = "HS256"):
    """Return a FastAPI dependency that decodes Bearer JWTs."""

    def get_auth_context(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    ) -> AuthContext:
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            payload = jwt.decode(
                credentials.credentials,
                jwt_secret,
                algorithms=[jwt_algorithm],
            )
            user_id = payload.get("sub")
            department = payload.get("department")
            role = payload.get("role")
            if user_id is None or department is None or role is None:
                raise credentials_exception
            return AuthContext(
                user_id=UUID(user_id),
                department=str(department),
                role=str(role),
            )
        except (JWTError, ValueError) as exc:
            raise credentials_exception from exc

    return get_auth_context
