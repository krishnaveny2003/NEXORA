from fastapi import Depends, HTTPException, status

from core.security import AuthContext, get_auth_context
from models.auth_enums import Department, Role


def _is_admin(auth: AuthContext) -> bool:
    """Return True when the user is CEO / global admin (any department)."""
    return auth.role == Role.admin


def require_sales_department(
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    """Allow sales staff or admin on all sales endpoints."""
    if _is_admin(auth):
        return auth
    if auth.department == Department.sales:
        return auth
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Sales department required",
    )
