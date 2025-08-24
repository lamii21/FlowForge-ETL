"""
Document Library Service - SharePoint-like functionality
Handles document libraries, file operations, and collaboration features
"""

import os
import shutil
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from fastapi import UploadFile, HTTPException, status
import aiofiles

from app.models.document_library import (
    DocumentLibrary, Document, DocumentLibraryPermission, DocumentPermission,
    DocumentComment, DocumentActivity, DocumentShare,
    DocumentLibraryType, DocumentStatus, PermissionLevel
)
from app.models.user import User
from app.core.config import settings
from app.utils.security import generate_token, hash_password, verify_password


class DocumentLibraryService:
    """Service for managing document libraries and documents"""
    
    def __init__(self, db: Session):
        self.db = db
        self.storage_path = getattr(settings, 'DOCUMENT_STORAGE_PATH', 'storage/documents')
        os.makedirs(self.storage_path, exist_ok=True)
    
    # Document Library Management
    
    def create_library(
        self,
        name: str,
        description: str,
        library_type: DocumentLibraryType,
        user_id: int,
        settings_config: Optional[Dict] = None
    ) -> DocumentLibrary:
        """Create a new document library"""
        
        # Check if library name already exists
        existing = self.db.query(DocumentLibrary).filter(
            DocumentLibrary.name == name
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Library with this name already exists"
            )
        
        # Create library
        library = DocumentLibrary(
            name=name,
            description=description,
            library_type=library_type,
            created_by=user_id
        )
        
        # Apply settings if provided
        if settings_config:
            library.enable_versioning = settings_config.get('enable_versioning', True)
            library.enable_approval = settings_config.get('enable_approval', False)
            library.enable_checkout = settings_config.get('enable_checkout', True)
            library.max_file_size = settings_config.get('max_file_size', 104857600)
            library.allowed_file_types = settings_config.get('allowed_file_types', [])
        
        self.db.add(library)
        self.db.commit()
        self.db.refresh(library)
        
        # Grant owner permission to creator
        self.grant_library_permission(
            library.id, user_id, PermissionLevel.OWNER, user_id
        )
        
        # Create library folder
        library_path = os.path.join(self.storage_path, str(library.id))
        os.makedirs(library_path, exist_ok=True)
        
        return library
    
    def get_libraries(self, user_id: int) -> List[DocumentLibrary]:
        """Get all libraries accessible to user"""
        return self.db.query(DocumentLibrary).join(
            DocumentLibraryPermission,
            DocumentLibrary.id == DocumentLibraryPermission.library_id
        ).filter(
            or_(
                DocumentLibraryPermission.user_id == user_id,
                DocumentLibrary.created_by == user_id
            )
        ).distinct().all()
    
    def get_library(self, library_id: int, user_id: int) -> Optional[DocumentLibrary]:
        """Get library if user has access"""
        if not self.check_library_permission(library_id, user_id, PermissionLevel.READ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this library"
            )
        
        return self.db.query(DocumentLibrary).filter(
            DocumentLibrary.id == library_id
        ).first()
    
    # Document Management
    
    async def upload_document(
        self,
        library_id: int,
        file: UploadFile,
        user_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        custom_metadata: Optional[Dict] = None
    ) -> Document:
        """Upload a new document to library"""
        
        # Check permissions
        if not self.check_library_permission(library_id, user_id, PermissionLevel.CONTRIBUTE):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to upload to this library"
            )
        
        # Get library
        library = self.db.query(DocumentLibrary).filter(
            DocumentLibrary.id == library_id
        ).first()
        if not library:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Library not found"
            )
        
        # Validate file
        if file.size > library.max_file_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size of {library.max_file_size} bytes"
            )
        
        file_extension = os.path.splitext(file.filename)[1].lower()
        if library.allowed_file_types and file_extension not in library.allowed_file_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_extension} not allowed in this library"
            )
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_path = os.path.join(str(library_id), f"{file_id}{file_extension}")
        full_path = os.path.join(self.storage_path, file_path)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        
        # Save file
        async with aiofiles.open(full_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # Create document record
        document = Document(
            library_id=library_id,
            name=file.filename,
            title=title or file.filename,
            description=description,
            file_path=file_path,
            file_size=file.size,
            content_type=file.content_type,
            tags=tags or [],
            custom_metadata=custom_metadata or {},
            created_by=user_id
        )
        
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        
        # Log activity
        self.log_activity(
            document.id, library_id, user_id,
            "document_uploaded",
            f"Document '{document.name}' uploaded to library '{library.name}'"
        )
        
        return document
    
    def get_documents(
        self,
        library_id: int,
        user_id: int,
        status_filter: Optional[DocumentStatus] = None,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Document]:
        """Get documents from library with filtering"""
        
        # Check permissions
        if not self.check_library_permission(library_id, user_id, PermissionLevel.READ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this library"
            )
        
        query = self.db.query(Document).filter(
            and_(
                Document.library_id == library_id,
                Document.is_current_version == True
            )
        )
        
        # Apply filters
        if status_filter:
            query = query.filter(Document.status == status_filter)
        
        if search:
            query = query.filter(
                or_(
                    Document.name.ilike(f"%{search}%"),
                    Document.title.ilike(f"%{search}%"),
                    Document.description.ilike(f"%{search}%")
                )
            )
        
        if tags:
            for tag in tags:
                query = query.filter(Document.tags.contains([tag]))
        
        return query.order_by(desc(Document.modified_at)).offset(offset).limit(limit).all()
    
    def checkout_document(self, document_id: int, user_id: int) -> Document:
        """Check out document for editing"""
        
        document = self.db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Check permissions
        if not self.check_document_permission(document_id, user_id, PermissionLevel.EDIT):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to check out this document"
            )
        
        # Check if already checked out
        if document.is_checked_out:
            if document.checked_out_by == user_id:
                return document  # Already checked out by this user
            else:
                checked_out_user = self.db.query(User).filter(
                    User.id == document.checked_out_by
                ).first()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Document is already checked out by {checked_out_user.full_name}"
                )
        
        # Check out document
        document.is_checked_out = True
        document.checked_out_by = user_id
        document.checked_out_at = datetime.utcnow()
        
        self.db.commit()
        
        # Log activity
        self.log_activity(
            document_id, document.library_id, user_id,
            "document_checked_out",
            f"Document '{document.name}' checked out for editing"
        )
        
        return document
    
    def checkin_document(
        self,
        document_id: int,
        user_id: int,
        file: Optional[UploadFile] = None,
        comment: Optional[str] = None,
        major_version: bool = False
    ) -> Document:
        """Check in document with optional new version"""
        
        document = self.db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Check if user has it checked out
        if not document.is_checked_out or document.checked_out_by != user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document is not checked out by you"
            )
        
        # If new file provided, create new version
        if file:
            # Create new version
            if major_version:
                new_major = document.version_major + 1
                new_minor = 0
            else:
                new_major = document.version_major
                new_minor = document.version_minor + 1
            
            # Save new file version
            file_extension = os.path.splitext(file.filename)[1].lower()
            file_id = str(uuid.uuid4())
            file_path = os.path.join(str(document.library_id), f"{file_id}{file_extension}")
            full_path = os.path.join(self.storage_path, file_path)
            
            # Save file (simplified for demo)
            with open(full_path, 'wb') as f:
                content = file.file.read()
                f.write(content)
            
            # Update document
            document.file_path = file_path
            document.file_size = file.size
            document.version_major = new_major
            document.version_minor = new_minor
            document.modified_by = user_id
            document.modified_at = datetime.utcnow()
        
        # Check in document
        document.is_checked_out = False
        document.checked_out_by = None
        document.checked_out_at = None
        
        self.db.commit()
        
        # Log activity
        activity_desc = f"Document '{document.name}' checked in"
        if comment:
            activity_desc += f" with comment: {comment}"
        
        self.log_activity(
            document_id, document.library_id, user_id,
            "document_checked_in",
            activity_desc
        )
        
        return document
    
    # Permission Management
    
    def grant_library_permission(
        self,
        library_id: int,
        user_id: int,
        permission_level: PermissionLevel,
        granted_by: int
    ) -> DocumentLibraryPermission:
        """Grant permission to library"""
        
        # Check if permission already exists
        existing = self.db.query(DocumentLibraryPermission).filter(
            and_(
                DocumentLibraryPermission.library_id == library_id,
                DocumentLibraryPermission.user_id == user_id
            )
        ).first()
        
        if existing:
            existing.permission_level = permission_level
            existing.granted_by = granted_by
            existing.granted_at = datetime.utcnow()
            permission = existing
        else:
            permission = DocumentLibraryPermission(
                library_id=library_id,
                user_id=user_id,
                permission_level=permission_level,
                granted_by=granted_by
            )
            self.db.add(permission)
        
        self.db.commit()
        return permission
    
    def check_library_permission(
        self,
        library_id: int,
        user_id: int,
        required_level: PermissionLevel
    ) -> bool:
        """Check if user has required permission level for library"""
        
        # Check if user is library owner
        library = self.db.query(DocumentLibrary).filter(
            DocumentLibrary.id == library_id
        ).first()
        if library and library.created_by == user_id:
            return True
        
        # Check explicit permissions
        permission = self.db.query(DocumentLibraryPermission).filter(
            and_(
                DocumentLibraryPermission.library_id == library_id,
                DocumentLibraryPermission.user_id == user_id
            )
        ).first()
        
        if not permission:
            return False
        
        # Permission hierarchy check
        permission_hierarchy = {
            PermissionLevel.READ: 1,
            PermissionLevel.CONTRIBUTE: 2,
            PermissionLevel.EDIT: 3,
            PermissionLevel.FULL_CONTROL: 4,
            PermissionLevel.OWNER: 5
        }
        
        user_level = permission_hierarchy.get(permission.permission_level, 0)
        required_level_value = permission_hierarchy.get(required_level, 0)
        
        return user_level >= required_level_value
    
    def check_document_permission(
        self,
        document_id: int,
        user_id: int,
        required_level: PermissionLevel
    ) -> bool:
        """Check if user has required permission level for document"""
        
        document = self.db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return False
        
        # Check library permission first
        return self.check_library_permission(document.library_id, user_id, required_level)
    
    # Utility Methods
    
    def log_activity(
        self,
        document_id: int,
        library_id: int,
        user_id: int,
        activity_type: str,
        description: str,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None
    ):
        """Log document activity"""
        
        activity = DocumentActivity(
            document_id=document_id,
            library_id=library_id,
            user_id=user_id,
            activity_type=activity_type,
            description=description,
            old_values=old_values,
            new_values=new_values
        )
        
        self.db.add(activity)
        self.db.commit()
