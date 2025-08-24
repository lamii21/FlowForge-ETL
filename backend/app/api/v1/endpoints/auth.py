"""
FlowForge ETL System - Authentication Endpoints
JWT-based authentication with role-based access control
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.core.database import get_db
from app.core.auth import get_current_user, security
from app.schemas.user import UserLogin, UserRegister, Token, User as UserSchema
from app.services.user_service import UserService
from app.utils.security import create_token_pair, verify_token
from app.models.audit_log import AuditLog

logger = structlog.get_logger()
router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    user_credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user and return JWT tokens
    """
    user = await UserService.authenticate_user(
        db, user_credentials.email, user_credentials.password
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create token pair
    token_data = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value
    }

    tokens = create_token_pair(token_data)

    logger.info("User logged in", user_id=user.id, email=user.email)
    return tokens


@router.post("/register", response_model=UserSchema)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user
    Note: In production, this might be restricted to admin users only
    """
    try:
        user = await UserService.create_user(db, user_data)
        logger.info("User registered", user_id=user.id, email=user.email)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token
    """
    # Verify refresh token
    payload = verify_token(credentials.credentials, token_type="refresh")
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    user_id = payload.get("sub")
    user = await UserService.get_user_by_id(db, user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )

    # Create new token pair
    token_data = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value
    }

    tokens = create_token_pair(token_data)

    logger.info("Token refreshed", user_id=user.id, email=user.email)
    return tokens


@router.post("/logout")
async def logout(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user (create audit log)
    Note: JWT tokens are stateless, so we can't invalidate them server-side
    without additional infrastructure like Redis blacklist
    """
    # Create audit log
    audit_log = AuditLog.create_log(
        action="logout",
        user_id=current_user.id,
        description=f"User logged out: {current_user.email}",
        metadata={"email": current_user.email}
    )
    db.add(audit_log)
    await db.commit()

    logger.info("User logged out", user_id=current_user.id, email=current_user.email)
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserSchema)
async def get_current_user_info(
    current_user = Depends(get_current_user)
):
    """
    Get current user information
    """
    return current_user
