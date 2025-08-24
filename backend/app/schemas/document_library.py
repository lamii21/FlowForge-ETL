"""
Document Library Pydantic Schemas
Request/Response models for SharePoint-like functionality
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.models.document_library import (
    DocumentLibraryType, DocumentStatus, PermissionLevel
)


# Document Library Schemas

class DocumentLibrarySettings(BaseModel):
    """Document library settings"""
    enable_versioning: bool = True
    enable_approval: bool = False
    enable_checkout: bool = True
    max_file_size: int = 104857600  # 100MB
    allowed_file_types: List[str] = []


class DocumentLibraryCreate(BaseModel):
    """Create document library request"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    library_type: DocumentLibraryType
    settings: Optional[DocumentLibrarySettings] = None


class DocumentLibraryUpdate(BaseModel):
    """Update document library request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    settings: Optional[DocumentLibrarySettings] = None


class DocumentLibraryResponse(BaseModel):
    """Document library response"""
    id: int
    name: str
    description: Optional[str]
    library_type: DocumentLibraryType
    enable_versioning: bool
    enable_approval: bool
    enable_checkout: bool
    max_file_size: int
    allowed_file_types: List[str]
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Statistics
    document_count: Optional[int] = None
    total_size: Optional[int] = None
    
    class Config:
        from_attributes = True


# Document Schemas

class DocumentCreate(BaseModel):
    """Create document request"""
    title: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = []
    custom_metadata: Dict[str, Any] = {}


class DocumentUpdate(BaseModel):
    """Update document request"""
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    custom_metadata: Optional[Dict[str, Any]] = None
    status: Optional[DocumentStatus] = None


class DocumentResponse(BaseModel):
    """Document response"""
    id: int
    library_id: int
    name: str
    title: Optional[str]
    description: Optional[str]
    file_size: Optional[int]
    content_type: Optional[str]
    status: DocumentStatus
    
    # Version info
    version_major: int
    version_minor: int
    version_label: Optional[str]
    is_current_version: bool
    
    # Checkout info
    is_checked_out: bool
    checked_out_by: Optional[int] = None
    checked_out_at: Optional[datetime] = None
    
    # Metadata
    tags: List[str]
    custom_metadata: Dict[str, Any]
    
    # Audit info
    created_by: int
    created_at: datetime
    modified_by: Optional[int]
    modified_at: Optional[datetime]
    
    # Related info
    creator_name: Optional[str] = None
    modifier_name: Optional[str] = None
    checked_out_user_name: Optional[str] = None
    library_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class DocumentVersionResponse(BaseModel):
    """Document version response"""
    id: int
    version_major: int
    version_minor: int
    version_label: Optional[str]
    file_size: Optional[int]
    created_by: int
    created_at: datetime
    creator_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# Permission Schemas

class DocumentLibraryPermissionCreate(BaseModel):
    """Grant library permission request"""
    user_id: int
    permission_level: PermissionLevel


class DocumentLibraryPermissionResponse(BaseModel):
    """Library permission response"""
    id: int
    library_id: int
    user_id: int
    permission_level: PermissionLevel
    granted_by: int
    granted_at: datetime
    
    # User info
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    granter_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class DocumentPermissionCreate(BaseModel):
    """Grant document permission request"""
    user_id: int
    permission_level: PermissionLevel


class DocumentPermissionResponse(BaseModel):
    """Document permission response"""
    id: int
    document_id: int
    user_id: int
    permission_level: PermissionLevel
    granted_by: int
    granted_at: datetime
    
    # User info
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    granter_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# Comment Schemas

class DocumentCommentCreate(BaseModel):
    """Create comment request"""
    content: str = Field(..., min_length=1)
    parent_comment_id: Optional[int] = None


class DocumentCommentUpdate(BaseModel):
    """Update comment request"""
    content: str = Field(..., min_length=1)
    is_resolved: Optional[bool] = None


class DocumentCommentResponse(BaseModel):
    """Comment response"""
    id: int
    document_id: int
    parent_comment_id: Optional[int]
    content: str
    is_resolved: bool
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    # User info
    author_name: Optional[str] = None
    author_email: Optional[str] = None
    
    # Replies
    replies: List['DocumentCommentResponse'] = []
    
    class Config:
        from_attributes = True


# Activity Schemas

class DocumentActivityResponse(BaseModel):
    """Document activity response"""
    id: int
    document_id: int
    library_id: int
    activity_type: str
    description: str
    old_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    user_id: int
    timestamp: datetime
    
    # User info
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    
    class Config:
        from_attributes = True


# Share Schemas

class DocumentShareCreate(BaseModel):
    """Create document share request"""
    share_type: str = Field(..., regex="^(link|email|internal)$")
    permission_level: PermissionLevel
    password_protected: bool = False
    password: Optional[str] = None
    expires_at: Optional[datetime] = None
    max_downloads: Optional[int] = None


class DocumentShareResponse(BaseModel):
    """Document share response"""
    id: int
    document_id: int
    share_token: str
    share_type: str
    permission_level: PermissionLevel
    password_protected: bool
    expires_at: Optional[datetime]
    max_downloads: Optional[int]
    download_count: int
    created_by: int
    created_at: datetime
    last_accessed: Optional[datetime]
    
    # Share URL
    share_url: Optional[str] = None
    
    class Config:
        from_attributes = True


# Search and Filter Schemas

class DocumentSearchRequest(BaseModel):
    """Document search request"""
    query: Optional[str] = None
    library_ids: Optional[List[int]] = None
    status_filter: Optional[DocumentStatus] = None
    tags: Optional[List[str]] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    modified_after: Optional[datetime] = None
    modified_before: Optional[datetime] = None
    created_by: Optional[int] = None
    file_types: Optional[List[str]] = None
    min_size: Optional[int] = None
    max_size: Optional[int] = None
    limit: int = Field(50, le=100)
    offset: int = Field(0, ge=0)


class DocumentSearchResponse(BaseModel):
    """Document search response"""
    documents: List[DocumentResponse]
    total_count: int
    has_more: bool
    search_time_ms: int


# Bulk Operations

class BulkDocumentOperation(BaseModel):
    """Bulk document operation request"""
    document_ids: List[int]
    operation: str = Field(..., regex="^(delete|move|copy|approve|reject)$")
    target_library_id: Optional[int] = None
    comment: Optional[str] = None


class BulkOperationResponse(BaseModel):
    """Bulk operation response"""
    operation: str
    total_documents: int
    successful: int
    failed: int
    errors: List[Dict[str, Any]] = []


# Statistics Schemas

class LibraryStatistics(BaseModel):
    """Library statistics"""
    total_documents: int
    total_size: int
    documents_by_status: Dict[str, int]
    documents_by_type: Dict[str, int]
    recent_activity_count: int
    checked_out_count: int
    pending_approval_count: int


class SystemStatistics(BaseModel):
    """System-wide statistics"""
    total_libraries: int
    total_documents: int
    total_storage_used: int
    active_users: int
    recent_uploads: int
    recent_downloads: int
    library_stats: List[LibraryStatistics]


# Update forward references
DocumentCommentResponse.model_rebuild()
