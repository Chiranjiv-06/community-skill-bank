"""
app/api/auth_routes.py

Registration, OAuth2 form-data login, and verified password reset endpoints.

POST /api/auth/register        — create new user account
POST /api/auth/login           — OAuth2 form-data login (also used by Swagger UI)
POST /api/auth/forgot-password — generate expiring single-use reset token (stored hashed)
POST /api/auth/reset-password  — verify single-use token and rotate password
POST /api/auth/change-password — authenticated password rotation
"""

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.schemas.schemas import UserCreate, UserOut, Token
from app.schemas.users import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    PasswordResetRequest,
)
from app.services.audit_service import AuditService
from app.utils.email_service import (
    is_password_reset_email_enabled,
    send_password_reset_email,
)
from app.utils.rate_limit import rate_limit
from app.utils.security import (
    create_access_token,
    get_current_user,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.utils.taxonomy import normalize_availability

RESET_TOKEN_TTL_MINUTES = 15

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    dependencies=[Depends(rate_limit("auth_register", max_requests=10, window_seconds=60))],
)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.

    - **role** defaults to `citizen_volunteer` if not specified.
    - Allowed public roles: `skilled_volunteer`, `citizen_volunteer`, `volunteer`
    - Email must be unique (normalized to lowercase).
    """
    normalized_email = user.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists",
        )

    if len(user.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long",
        )

    # Prevent privilege escalation during public registration
    allowed_public_roles = {"citizen_volunteer", "skilled_volunteer", "volunteer"}
    assigned_role = user.role or "citizen_volunteer"

    if assigned_role == "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin role cannot be assigned through public registration",
        )

    if assigned_role not in allowed_public_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role. Allowed public roles: {', '.join(sorted(allowed_public_roles))}",
        )

    new_user = User(
        full_name=user.full_name,
        email=normalized_email,
        hashed_password=hash_password(user.password),
        phone=user.phone,
        location=user.location,
        latitude=user.latitude,
        longitude=user.longitude,
        certifications=user.certifications,
        availability=normalize_availability(user.availability),
        role=assigned_role,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    AuditService.record_event(
        db=db,
        action="USER_REGISTER",
        entity_type="user",
        entity_id=new_user.id,
        actor_user_id=new_user.id,
        outcome="success",
        metadata={"role": new_user.role},
    )

    return new_user


@router.post(
    "/login",
    response_model=Token,
    summary="Login with form-data (OAuth2 compatible, used by Swagger UI)",
    dependencies=[Depends(rate_limit("auth_login", max_requests=20, window_seconds=60))],
)
def login_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    Authenticate using OAuth2 form-data (username = email).

    Returns a Bearer token with sub=user_id, email, role.
    """
    normalized_email = form_data.username.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()

    if not user or not verify_password(form_data.password, str(user.hashed_password)):
        AuditService.record_event(
            db=db,
            action="AUTH_LOGIN_FAILURE",
            entity_type="auth",
            entity_id=None,
            actor_user_id=None,
            outcome="failure",
            metadata={"reason": "invalid_credentials"},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        AuditService.record_event(
            db=db,
            action="AUTH_LOGIN_FAILURE",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            outcome="failure",
            metadata={"reason": "inactive_account"},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    AuditService.record_event(
        db=db,
        action="AUTH_LOGIN_SUCCESS",
        entity_type="user",
        entity_id=user.id,
        actor_user_id=user.id,
        outcome="success",
        metadata={"role": user.role},
    )

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post(
    "/forgot-password",
    summary="Request an expiring single-use password reset token",
    dependencies=[Depends(rate_limit("auth_forgot_password", max_requests=5, window_seconds=60))],
)
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a single-use, expiring password reset token and deliver it via SMTP.
    Explicitly disabled (HTTP 503) when SMTP email delivery is not configured,
    directing callers to administrator-issued single-use recovery tokens.
    """
    if not is_password_reset_email_enabled():
        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_RESET_DISABLED",
            entity_type="auth",
            entity_id=None,
            actor_user_id=None,
            outcome="failure",
            metadata={"reason": "smtp_not_configured"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Self-service password reset email delivery is currently disabled "
                "(SMTP not configured). Contact an administrator to obtain a single-use recovery token."
            ),
        )

    normalized_email = data.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email, User.is_active.is_(True)).first()

    if user:
        now = datetime.now(timezone.utc)
        # Invalidate any previously issued unused reset tokens for this user
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update({"used_at": now}, synchronize_session=False)

        raw_token = secrets.token_urlsafe(32)
        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_reset_token(raw_token),
            expires_at=now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES),
        )
        db.add(reset_record)
        db.flush()

        try:
            send_password_reset_email(user.email, raw_token, ttl_minutes=RESET_TOKEN_TTL_MINUTES)
        except Exception as exc:
            db.rollback()
            AuditService.record_event(
                db=db,
                action="AUTH_PASSWORD_RESET_EMAIL_FAILURE",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=user.id,
                outcome="failure",
                metadata={"reason": str(exc)[:120]},
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to deliver password reset email via SMTP. Contact an administrator.",
            )

        db.commit()

        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_RESET_REQUEST",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            outcome="success",
            metadata={"ttl_minutes": RESET_TOKEN_TTL_MINUTES, "delivery": "smtp"},
        )
    else:
        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_RESET_REQUEST",
            entity_type="auth",
            entity_id=None,
            actor_user_id=None,
            outcome="failure",
            metadata={"reason": "account_not_found_or_inactive"},
        )

    return {
        "message": (
            "If an active account exists for this email, a single-use reset token "
            "has been sent via email."
        )
    }


@router.post(
    "/reset-password",
    summary="Complete password reset using a verified single-use expiring token",
    dependencies=[Depends(rate_limit("auth_reset_password", max_requests=10, window_seconds=60))],
)
def reset_password(
    data: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    """
    Verify an expiring single-use reset token (stored as SHA-256 hash) and rotate password.
    """
    token_hash = hash_reset_token(data.token.strip())
    now = datetime.now(timezone.utc)

    reset_record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash)
        .first()
    )

    if not reset_record or reset_record.used_at is not None:
        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_RESET",
            entity_type="auth",
            entity_id=None,
            actor_user_id=None,
            outcome="failure",
            metadata={"reason": "invalid_or_used_token"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token",
        )

    expires_at = reset_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now:
        reset_record.used_at = now
        db.commit()
        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_RESET",
            entity_type="user",
            entity_id=reset_record.user_id,
            actor_user_id=reset_record.user_id,
            outcome="failure",
            metadata={"reason": "expired_token"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired",
        )

    user = db.query(User).filter(User.id == reset_record.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account not found or inactive",
        )

    # Consume token atomically with password update
    reset_record.used_at = now
    user.hashed_password = hash_password(data.new_password)
    db.commit()
    db.refresh(user)

    AuditService.record_event(
        db=db,
        action="AUTH_PASSWORD_RESET",
        entity_type="user",
        entity_id=user.id,
        actor_user_id=user.id,
        outcome="success",
        metadata={"method": "verified_single_use_token"},
    )

    return {"message": "Password updated successfully. You can now sign in."}


@router.post(
    "/change-password",
    summary="Rotate password for the currently authenticated user",
    dependencies=[Depends(rate_limit("auth_change_password", max_requests=10, window_seconds=60))],
)
def change_password(
    data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow an authenticated user to change their own password after verifying current_password."""
    if not verify_password(data.current_password, str(current_user.hashed_password)):
        AuditService.record_event(
            db=db,
            action="AUTH_PASSWORD_CHANGE",
            entity_type="user",
            entity_id=current_user.id,
            actor_user_id=current_user.id,
            outcome="failure",
            metadata={"reason": "incorrect_current_password"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.hashed_password = hash_password(data.new_password)
    db.commit()

    AuditService.record_event(
        db=db,
        action="AUTH_PASSWORD_CHANGE",
        entity_type="user",
        entity_id=current_user.id,
        actor_user_id=current_user.id,
        outcome="success",
        metadata={"method": "authenticated_rotation"},
    )

    return {"message": "Password updated successfully."}
