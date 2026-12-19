from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.validators import find_duplicate_user, find_user_by_username_or_email
from core.security import (
    create_access_token,
    get_user_for_refresh,
    hash_password,
    verify_password,
)
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger(__name__)


@router.post(
    "/sign-up",
    response_model=schemas.TokenResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="SignUp",
)
def sign_up(
    payload: schemas.SignUpRequest,
    db: Session = Depends(get_db),
):
    """Register a new user and return an access token."""
    duplicate = find_duplicate_user(db, str(payload.email), payload.username)
    if duplicate is not None:
        logger.warning("Sign-up duplicate: email=%s username=%s", payload.email, payload.username)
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
    token = create_access_token(user)
    logger.info("User signed up: %s", user.user_id)
    return schemas.TokenResponse(
        access_token=token,
        user=schemas.UserResponse.model_validate(user),
    )


@router.post(
    "/sign-in",
    response_model=schemas.TokenResponse,
    operation_id="SignIn",
)
def sign_in(
    payload: schemas.SignInRequest,
    db: Session = Depends(get_db),
):
    """Authenticate with username or email and password."""
    user = find_user_by_username_or_email(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        logger.warning("Failed sign-in attempt for login=%s", payload.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        logger.warning("Inactive user sign-in attempt: %s", user.user_id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    token = create_access_token(user)
    logger.info("User signed in: %s", user.user_id)
    return schemas.TokenResponse(
        access_token=token,
        user=schemas.UserResponse.model_validate(user),
    )


@router.post(
    "/refresh",
    response_model=schemas.TokenResponse,
    operation_id="RefreshToken",
)
def refresh_token(
    user: orm.User = Depends(get_user_for_refresh),
):
    """Issue a new access token using the current (possibly expired) Bearer JWT."""
    token = create_access_token(user)
    logger.info("Token refreshed for user: %s", user.user_id)
    return schemas.TokenResponse(
        access_token=token,
        user=schemas.UserResponse.model_validate(user),
    )
