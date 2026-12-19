from fastapi import Depends, HTTPException, status

from core.security import AuthContext, get_auth_context
from models.auth_enums import Department, Role


def _is_admin(auth: AuthContext) -> bool:
    """Return True when the user is CEO / global admin (any department)."""
    return auth.role == Role.admin


def require_purchasing_department(
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    """Allow purchasing staff or admin on all purchase endpoints."""
    if _is_admin(auth):
        return auth
    if auth.department != Department.purchasing:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Purchasing department required",
        )
    return auth


def require_get_all_raw_material_access(
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    """Allow purchasing staff, inventory managers, or admin to list raw materials."""
    if _is_admin(auth):
        return auth
    if auth.department == Department.purchasing:
        return auth
    if auth.department == Department.inventory and auth.role == Role.manager:
        return auth
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Purchasing department or inventory manager role required",
    )
