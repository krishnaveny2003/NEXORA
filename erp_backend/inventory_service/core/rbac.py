from fastapi import Depends, HTTPException, status

from core.security import AuthContext, get_auth_context
from models.auth_enums import Department, Role


def _is_admin(auth: AuthContext) -> bool:
    """Return True when the user has the global admin (CEO) role."""
    return auth.role == Role.admin


def require_inventory_staff(
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    """Allow inventory department staff or admin on all write/detail endpoints."""
    if _is_admin(auth):
        return auth
    if auth.department == Department.inventory:
        return auth
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Inventory department required",
    )


def require_inventory_list_reader(
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    """Allow inventory, production, purchasing managers, or admin to list inventory."""
    if _is_admin(auth):
        return auth
    if auth.department in (Department.inventory, Department.production):
        return auth
    if auth.department == Department.purchasing and auth.role == Role.manager:
        return auth
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "Inventory department, production department, "
            "or purchasing manager role required"
        ),
    )
