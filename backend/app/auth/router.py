import logging
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.models import (
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
)
from app.auth.security import create_access_token, hash_password, verify_password
from app.auth.dependencies import get_current_user, require_admin, require_account_manager
from app.database.repositories import UserRepository, AuditLogRepository

logger = logging.getLogger("blockintel.auth")

router = APIRouter(prefix="/api/auth", tags=["Authentication & User Management"])


@router.post("/login", response_model=TokenResponse)
async def login(request: Request, body: LoginRequest):
    """Authenticate with email and password to receive a signed JWT access token."""
    normalized_email = body.email.strip().lower()
    client_ip = request.client.host if request.client else "unknown"

    user = await UserRepository.get_by_email(normalized_email)
    if not user:
        await AuditLogRepository.log_event(
            action="login_failed",
            actor_email=normalized_email,
            success=False,
            details="User not found",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify Argon2 password hash
    password_hash = user.get("password_hash", "")
    if not verify_password(body.password, password_hash):
        await AuditLogRepository.log_event(
            action="login_failed",
            actor_user_id=user["id"],
            actor_email=normalized_email,
            success=False,
            details="Incorrect password",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check active status
    if not user.get("is_active", True):
        await AuditLogRepository.log_event(
            action="login_blocked",
            actor_user_id=user["id"],
            actor_email=normalized_email,
            success=False,
            details="Deactivated account attempted login",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact an administrator.",
        )

    # Issue access token
    token, expires_in = create_access_token({
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
        "name": user["name"],
    })

    # Update last login
    await UserRepository.update_last_login(user["id"])

    # Log successful login
    await AuditLogRepository.log_event(
        action="login_success",
        actor_user_id=user["id"],
        actor_email=normalized_email,
        success=True,
        details=f"Issued JWT token with role '{user['role']}'",
        ip_address=client_ip,
    )

    safe_user = dict(user)
    safe_user.pop("password_hash", None)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": safe_user,
    }


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    safe_user = dict(current_user)
    safe_user.pop("password_hash", None)
    return safe_user


@router.post("/logout")
async def logout(
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Log out the current session and record an audit event."""
    client_ip = request.client.host if request.client else "unknown"
    await AuditLogRepository.log_event(
        action="logout",
        actor_user_id=current_user["id"],
        actor_email=current_user["email"],
        success=True,
        details="User logged out session",
        ip_address=client_ip,
    )
    return {
        "status": "success",
        "message": "Logged out successfully. In-memory token cleared on client.",
    }


# ---------------------------------------------------------------------------
# Administrator-Only User Management Endpoints
# ---------------------------------------------------------------------------

@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user_account(
    body: UserCreate,
    current_manager: Dict[str, Any] = Depends(require_account_manager),
):
    """Provision a viewer, recruiter, or issuer account."""
    if body.role == "admin" and current_manager.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Issuers cannot create administrator accounts.")

    hashed_pwd = hash_password(body.password)

    try:
        new_user = await UserRepository.create_user(
            name=body.name,
            email=body.email,
            password_hash=hashed_pwd,
            role=body.role,
            is_active=True,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    await AuditLogRepository.log_event(
        action="user_created",
        actor_user_id=current_manager["id"],
        actor_email=current_manager["email"],
        resource_id=new_user["id"],
        success=True,
        details=f"Created {body.role} account for {body.email}",
    )

    safe_user = dict(new_user)
    safe_user.pop("password_hash", None)
    return safe_user


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    _: Dict[str, Any] = Depends(require_account_manager),
):
    """List application users for administrators and issuers."""
    return await UserRepository.list_users(skip=skip, limit=limit)


@router.patch("/users/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: str,
    body: UpdateUserStatusRequest,
    current_manager: Dict[str, Any] = Depends(require_account_manager),
):
    """Activate or deactivate a non-administrator user account."""
    if user_id == current_manager["id"] and not body.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )

    target_user = await UserRepository.get_by_id(user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if current_manager.get("role") != "admin" and target_user.get("role") == "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Issuers cannot manage administrator accounts.")

    updated_user = await UserRepository.update_status(user_id, body.is_active)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    await AuditLogRepository.log_event(
        action="user_status_updated",
        actor_user_id=current_manager["id"],
        actor_email=current_manager["email"],
        resource_id=user_id,
        success=True,
        details=f"Updated is_active to {body.is_active} for user {user_id}",
    )

    return updated_user


@router.patch("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: str,
    body: UpdateUserRoleRequest,
    current_manager: Dict[str, Any] = Depends(require_account_manager),
):
    """Change a non-administrator user role; only admins can assign admin."""
    target_user = await UserRepository.get_by_id(user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if current_manager.get("role") != "admin":
        if target_user.get("role") == "admin" or body.role == "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Issuers cannot assign or manage administrator roles.")

    updated_user = await UserRepository.update_role(user_id, body.role)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    await AuditLogRepository.log_event(
        action="user_role_updated",
        actor_user_id=current_manager["id"],
        actor_email=current_manager["email"],
        resource_id=user_id,
        success=True,
        details=f"Updated role to {body.role} for user {user_id}",
    )

    return updated_user
