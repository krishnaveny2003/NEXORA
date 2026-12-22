from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from api.app.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    user_id: UUID
    department: str
    role: str


def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthContext:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_settings()
    if not settings.jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = UUID(payload["sub"])
        department = payload["department"]
        role = payload["role"]
    except (JWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if (
        not isinstance(department, str)
        or department
        not in {
            "sales",
            "production",
            "inventory",
            "purchasing",
            "finance",
            "hr",
            "admin",
        }
        or not isinstance(role, str)
        or role not in {"manager", "employee", "admin"}
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unsupported department or role",
        )

    return AuthContext(user_id=user_id, department=department, role=role)


def require_admin(user: AuthContext = Depends(get_auth_context)) -> AuthContext:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return user


def require_department_manager(department: str):
    def authorize(user: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if user.role == "admin":
            return user
        if user.role != "manager" or user.department != department:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Department manager access required",
            )
        return user

    return authorize


def require_report_access(
    request: Request,
    user: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    if user.role == "admin":
        return user

    report_path = request.url.path.removeprefix("/api/v1/reports/")
    department_by_prefix = {
        "sales/": "sales",
        "purchase/": "purchasing",
        "inventory/": "inventory",
        "production/": "production",
    }
    required_department = next(
        (
            department
            for prefix, department in department_by_prefix.items()
            if report_path.startswith(prefix)
        ),
        None,
    )
    if (
        required_department is not None
        and user.role == "manager"
        and user.department == required_department
    ):
        return user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Report access is not permitted",
    )
