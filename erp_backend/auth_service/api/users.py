from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.validators import find_duplicate_user, find_user_by_username
from core.security import get_current_user, hash_password, verify_password
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from models.orm import Department, Role

router = APIRouter(prefix="/users/me", tags=["users"])
logger = get_logger(__name__)


@router.get(
    "/by-username/{username}",
    response_model=schemas.UserResponse,
    operation_id="GetCurrentUserInformationByUsername",
)
def get_current_user_information_by_username(
    username: str,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return profile for the signed-in user when username matches; admins may query any username."""
    if current_user.username == username:
        logger.debug("Current user fetched own profile: %s", username)
        return schemas.UserResponse.model_validate(current_user)

    if current_user.role == Role.admin:
        user = find_user_by_username(db, username)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        logger.debug("Admin %s fetched user by username: %s", current_user.user_id, username)
        return schemas.UserResponse.model_validate(user)

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You may only access your own username",
    )


@router.patch(
    "/username",
    response_model=schemas.UserResponse,
    operation_id="ChangeUsername",
)
def change_username(
    payload: schemas.ChangeUsernameRequest,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's username."""
    duplicate = find_duplicate_user(
        db,
        current_user.email,
        payload.username,
        exclude_user_id=current_user.user_id,
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    current_user.username = payload.username
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        ) from exc

    db.refresh(current_user)
    logger.info("Username changed for user: %s", current_user.user_id)
    return current_user


@router.patch(
    "/password",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="ChangePassword",
)
def change_password(
    payload: schemas.ChangePasswordRequest,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's password."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    logger.info("Password changed for user: %s", current_user.user_id)


@router.patch(
    "/role",
    response_model=schemas.UserResponse,
    operation_id="ChangeRole",
)
def change_role(
    payload: schemas.ChangeRoleRequest,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's role."""
    if payload.role is Role.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role assignment is restricted to administrators",
        )
    if current_user.department is Department.admin:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Admin department requires the Admin role",
        )
    current_user.role = payload.role
    db.commit()
    db.refresh(current_user)
    logger.info("Role changed for user: %s to %s", current_user.user_id, payload.role)
    return current_user


@router.patch(
    "/department",
    response_model=schemas.UserResponse,
    operation_id="ChangeDepartement",
)
def change_department(
    payload: schemas.ChangeDepartmentRequest,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's department."""
    if payload.department is Department.admin and current_user.role is not Role.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin department assignment is restricted to administrators",
        )
    current_user.department = payload.department
    db.commit()
    db.refresh(current_user)
    logger.info(
        "Department changed for user: %s to %s",
        current_user.user_id,
        payload.department,
    )
    return current_user


@router.patch(
    "/name",
    response_model=schemas.UserResponse,
    operation_id="ChangeFirstOrLastName",
)
def change_first_or_last_name(
    payload: schemas.ChangeNameRequest,
    current_user: orm.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's first and/or last name."""
    if payload.first_name is None and payload.last_name is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide first_name and/or last_name",
        )

    if payload.first_name is not None:
        current_user.first_name = payload.first_name
    if payload.last_name is not None:
        current_user.last_name = payload.last_name

    db.commit()
    db.refresh(current_user)
    logger.info("Name changed for user: %s", current_user.user_id)
    return current_user
