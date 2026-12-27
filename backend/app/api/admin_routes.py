"""
app/api/admin_routes.py

Admin-only management endpoints.

GET   /api/admin/users              — List all users with full details
PATCH /api/admin/users/{id}/role    — Change a user's role
GET   /api/admin/stats              — Quick platform statistics
"""

from datetime import datetime, timedelta, timezone
import secrets
from typing import List, Optional, cast

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.models.models import Skill, Emergency
from app.utils.security import get_current_admin, hash_reset_token


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)

# Valid roles that an admin can assign
VALID_ROLES = {"admin", "skilled_volunteer", "citizen_volunteer", "volunteer"}


# ---------------------------------------------------------------------------
# Schemas (admin-specific, include sensitive fields)
# ---------------------------------------------------------------------------

class AdminUserView(BaseModel):
    """Full user view for admin panel."""
    id: int
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    role: str
    bio: Optional[str] = None
    availability: Optional[str] = None
    is_active: bool
    certifications: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RoleUpdate(BaseModel):
    """Request body for changing a user's role."""
    role: str


class StatusUpdate(BaseModel):
    """Request body for activating/deactivating a user account."""
    is_active: bool


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserView,
    summary="Activate or deactivate a user account (admin only)",
)
def update_user_status(
    user_id: int,
    body: StatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Activate or deactivate a user account. Admin cannot deactivate self."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if cast(int, user.id) == cast(int, current_admin.id) and not body.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account",
        )

    setattr(user, "is_active", body.is_active)
    db.commit()
    db.refresh(user)

    from app.services.audit_service import AuditService
    AuditService.record_event(
        db=db,
        action="USER_STATUS_CHANGE",
        entity_type="user",
        entity_id=cast(int, user.id),
        actor_user_id=cast(int, current_admin.id),
        outcome="success",
        metadata={"is_active": body.is_active},
    )
    return user


@router.post(
    "/users/{user_id}/reset-token",
    summary="Issue a single-use expiring password reset token for a user (admin recovery desk)",
)
def admin_issue_reset_token(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """
    Generate a 15-minute single-use password reset token on behalf of an out-of-band verified user.
    Only the SHA-256 hash is persisted; the raw token is returned once to the authenticated admin.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    now = datetime.now(timezone.utc)
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now}, synchronize_session=False)

    raw_token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(minutes=15)
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(raw_token),
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()

    from app.services.audit_service import AuditService
    AuditService.record_event(
        db=db,
        action="ADMIN_RESET_TOKEN_ISSUED",
        entity_type="user",
        entity_id=cast(int, user.id),
        actor_user_id=cast(int, current_admin.id),
        outcome="success",
        metadata={"expires_in_minutes": 15},
    )

    return {
        "user_id": user.id,
        "reset_token": raw_token,
        "expires_at": expires_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/users",
    response_model=List[AdminUserView],
    summary="List all users (admin only)",
)
def list_all_users(
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    """
    Return all registered users.

    Optionally filter by:
    - role: skilled_volunteer, citizen_volunteer, admin, volunteer
    - is_active: true or false
    """
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active.is_(is_active))
    return query.order_by(User.id).all()


@router.patch(
    "/users/{user_id}/role",
    response_model=AdminUserView,
    summary="Change a user's role (admin only)",
)
def update_user_role(
    user_id: int,
    body: RoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """
    Update the role of a user. Admin only.

    Valid roles: admin, skilled_volunteer, citizen_volunteer, volunteer
    """
    if body.role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role. Valid options: {', '.join(sorted(VALID_ROLES))}",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Prevent admin from accidentally removing their own admin role
    if cast(int, user.id) == cast(int, current_admin.id) and body.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own admin role",
        )

    setattr(user, "role", body.role)
    db.commit()
    db.refresh(user)

    from app.services.audit_service import AuditService
    AuditService.record_event(
        db=db,
        action="USER_ROLE_CHANGE",
        entity_type="user",
        entity_id=cast(int, user.id),
        actor_user_id=cast(int, current_admin.id),
        outcome="success",
        metadata={"new_role": body.role},
    )

    return user


@router.get(
    "/stats",
    summary="Platform statistics (admin only)",
)
def platform_stats(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    """
    Return quick platform statistics for the admin dashboard.
    """
    total_users = db.query(User).count()
    skilled = db.query(User).filter(User.role == "skilled_volunteer").count()
    citizen = db.query(User).filter(
        User.role.in_(["citizen_volunteer", "volunteer"])
    ).count()
    admins = db.query(User).filter(User.role == "admin").count()
    active_users = db.query(User).filter(User.is_active.is_(True)).count()

    total_emergencies = db.query(Emergency).count()
    open_emergencies = db.query(Emergency).filter(Emergency.status == "open").count()
    in_progress = db.query(Emergency).filter(Emergency.status == "in_progress").count()
    resolved = db.query(Emergency).filter(Emergency.status == "resolved").count()

    total_skills = db.query(Skill).count()

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "skilled_volunteers": skilled,
            "citizen_volunteers": citizen,
            "admins": admins,
        },
        "emergencies": {
            "total": total_emergencies,
            "open": open_emergencies,
            "in_progress": in_progress,
            "resolved": resolved,
        },
        "skills": {
            "total": total_skills,
        },
    }
