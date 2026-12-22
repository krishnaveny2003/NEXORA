from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.validators import find_duplicate_user
from core.security import hash_password, require_admin, verify_password
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from models.orm import Department, Role

router = APIRouter(prefix="/users", tags=["users"])
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[schemas.UserResponse],
    operation_id="GetAllUsers",
)
def get_all_users(
    _admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return all users (admin only)."""
    users = db.query(orm.User).order_by(orm.User.username).all()
    logger.info("Admin %s listed all users (%s)", _admin.user_id, len(users))
    return [schemas.UserResponse.model_validate(user) for user in users]


@router.get(
    "/{user_id}",
    response_model=schemas.UserResponse,
    operation_id="GetUserById",
)
def get_user_by_id(
    user_id: UUID,
    _admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return a single user by id (admin only)."""
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    logger.debug("Admin %s fetched user %s", _admin.user_id, user_id)
    return schemas.UserResponse.model_validate(user)


@router.post(
    "/admin/create",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="AdminCreateUser",
)
def admin_create_user(
    payload: schemas.AdminCreateUserRequest,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a user account directly (admin only, no self-registration flow)."""
    if payload.role is Role.admin and db.query(orm.User).filter(
        orm.User.role == Role.admin
    ).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An Admin account already exists",
        )

    duplicate = find_duplicate_user(db, str(payload.email), payload.username)
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already exists",
        )

    user = orm.User(
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=str(payload.email),
        username=payload.username,
        password_hash=hash_password(payload.password),
        department=payload.department,
        role=payload.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already exists",
        ) from exc

    db.refresh(user)
    logger.info("Admin %s created user %s", admin.user_id, user.user_id)
    return schemas.UserResponse.model_validate(user)


@router.patch(
    "/{user_id}/role",
    response_model=schemas.UserResponse,
    operation_id="AdminUpdateUserRole",
)
def admin_update_user_role(
    user_id: UUID,
    payload: schemas.ChangeRoleRequest,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update a user's role (admin only)."""
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if payload.role is Role.admin and db.query(orm.User).filter(
        orm.User.role == Role.admin,
        orm.User.user_id != user_id,
    ).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An Admin account already exists",
        )
    if user.department is Department.admin and payload.role is not Role.admin:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Admin department requires the Admin role",
        )
    user.role = payload.role
    db.commit()
    db.refresh(user)
    logger.info("Admin %s set user %s role to %s", admin.user_id, user_id, payload.role)
    return schemas.UserResponse.model_validate(user)


@router.patch(
    "/{user_id}/department",
    response_model=schemas.UserResponse,
    operation_id="AdminUpdateUserDepartment",
)
def admin_update_user_department(
    user_id: UUID,
    payload: schemas.ChangeDepartmentRequest,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update a user's department (admin only)."""
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if payload.department is Department.admin and user.role is not Role.admin:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Admin department requires the Admin role",
        )
    user.department = payload.department
    db.commit()
    db.refresh(user)
    logger.info("Admin %s set user %s department to %s", admin.user_id, user_id, payload.department)
    return schemas.UserResponse.model_validate(user)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="AdminDeleteUser",
)
def admin_delete_user(
    user_id: UUID,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a user account (admin only). Cannot delete yourself."""
    if user_id == admin.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account",
        )

    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    db.delete(user)
    db.commit()
    logger.info("Admin %s deleted user %s", admin.user_id, user_id)


@router.patch(
    "/{user_id}/deactivate",
    response_model=schemas.UserResponse,
    operation_id="AdminDeactivateUser",
)
def admin_deactivate_user(
    user_id: UUID,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Deactivate a user account so they can no longer sign in (admin only)."""
    if user_id == admin.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account",
        )
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_active = False
    db.commit()
    db.refresh(user)
    logger.info("Admin %s deactivated user %s", admin.user_id, user_id)
    return schemas.UserResponse.model_validate(user)


@router.patch(
    "/{user_id}/reactivate",
    response_model=schemas.UserResponse,
    operation_id="AdminReactivateUser",
)
def admin_reactivate_user(
    user_id: UUID,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Reactivate a previously deactivated user account (admin only)."""
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_active = True
    db.commit()
    db.refresh(user)
    logger.info("Admin %s reactivated user %s", admin.user_id, user_id)
    return schemas.UserResponse.model_validate(user)


@router.patch(
    "/{user_id}/password",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="AdminResetUserPassword",
)
def admin_reset_user_password(
    user_id: UUID,
    payload: schemas.AdminResetPasswordRequest,
    admin: orm.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Reset another user's password (admin only)."""
    user = db.query(orm.User).filter(orm.User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    logger.info("Admin %s reset password for user %s", admin.user_id, user_id)
