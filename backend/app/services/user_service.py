"""
FlowForge ETL System - User Service
Business logic for user management operations
"""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.sql import func
from datetime import datetime
import structlog

from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.utils.security import get_password_hash, verify_password
from app.models.audit_log import AuditLog

logger = structlog.get_logger()


class UserService:
    """Service class for user management operations"""
    
    @staticmethod
    async def create_user(db: AsyncSession, user_data: UserCreate, created_by: Optional[User] = None) -> User:
        """
        Create a new user
        """
        # Check if user already exists
        result = await db.execute(select(User).where(User.email == user_data.email))
        if result.scalar_one_or_none():
            raise ValueError("User with this email already exists")
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user
        user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            role=user_data.role,
            is_active=user_data.is_active,
        )
        
        db.add(user)
        await db.flush()  # Get the user ID
        
        # Create audit log
        audit_log = AuditLog.create_log(
            action="user_created",
            user_id=created_by.id if created_by else None,
            resource_type="user",
            resource_id=str(user.id),
            description=f"User created: {user.email}",
            metadata={
                "email": user.email,
                "role": user.role.value,
                "created_by": created_by.email if created_by else "system"
            }
        )
        db.add(audit_log)
        
        await db.commit()
        await db.refresh(user)
        
        logger.info("User created", user_id=user.id, email=user.email, role=user.role.value)
        return user
    
    @staticmethod
    async def authenticate_user(db: AsyncSession, email: str, password: str) -> Optional[User]:
        """
        Authenticate user with email and password
        """
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.hashed_password):
            # Create audit log for failed login
            audit_log = AuditLog.create_log(
                action="login_failed",
                description=f"Failed login attempt for email: {email}",
                success="false",
                metadata={"email": email}
            )
            db.add(audit_log)
            await db.commit()
            return None
        
        if not user.is_active:
            # Create audit log for inactive user login attempt
            audit_log = AuditLog.create_log(
                action="login_failed",
                user_id=user.id,
                description=f"Login attempt by inactive user: {email}",
                success="false",
                metadata={"email": email, "reason": "inactive_user"}
            )
            db.add(audit_log)
            await db.commit()
            return None
        
        # Update last login time
        await db.execute(
            update(User)
            .where(User.id == user.id)
            .values(last_login=func.now())
        )
        
        # Create audit log for successful login
        audit_log = AuditLog.create_log(
            action="login_success",
            user_id=user.id,
            description=f"Successful login: {email}",
            metadata={"email": email}
        )
        db.add(audit_log)
        
        await db.commit()
        await db.refresh(user)
        
        logger.info("User authenticated", user_id=user.id, email=user.email)
        return user
    
    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
        """
        Get user by ID
        """
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
        """
        Get user by email
        """
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_users(
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 100,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None
    ) -> List[User]:
        """
        Get list of users with optional filtering
        """
        query = select(User)
        
        if role is not None:
            query = query.where(User.role == role)
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        
        query = query.offset(skip).limit(limit).order_by(User.created_at.desc())
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def update_user(
        db: AsyncSession, 
        user_id: int, 
        user_data: UserUpdate,
        updated_by: User
    ) -> Optional[User]:
        """
        Update user information
        """
        user = await UserService.get_user_by_id(db, user_id)
        if not user:
            return None
        
        update_data = user_data.dict(exclude_unset=True)
        
        # Hash password if provided
        if "password" in update_data:
            update_data["hashed_password"] = get_password_hash(update_data.pop("password"))
        
        # Update user fields
        for field, value in update_data.items():
            setattr(user, field, value)
        
        # Create audit log
        audit_log = AuditLog.create_log(
            action="user_updated",
            user_id=updated_by.id,
            resource_type="user",
            resource_id=str(user.id),
            description=f"User updated: {user.email}",
            metadata={
                "updated_fields": list(update_data.keys()),
                "updated_by": updated_by.email
            }
        )
        db.add(audit_log)
        
        await db.commit()
        await db.refresh(user)
        
        logger.info("User updated", user_id=user.id, updated_fields=list(update_data.keys()))
        return user
    
    @staticmethod
    async def delete_user(db: AsyncSession, user_id: int, deleted_by: User) -> bool:
        """
        Soft delete user (deactivate)
        """
        user = await UserService.get_user_by_id(db, user_id)
        if not user:
            return False
        
        user.is_active = False
        
        # Create audit log
        audit_log = AuditLog.create_log(
            action="user_deleted",
            user_id=deleted_by.id,
            resource_type="user",
            resource_id=str(user.id),
            description=f"User deactivated: {user.email}",
            metadata={
                "deleted_by": deleted_by.email
            }
        )
        db.add(audit_log)
        
        await db.commit()
        
        logger.info("User deactivated", user_id=user.id, email=user.email)
        return True
