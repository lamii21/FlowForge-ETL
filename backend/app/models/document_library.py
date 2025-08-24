"""
Document Library Models for SharePoint-like functionality
Collaborative file sharing and document management
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.models.base import Base


class DocumentLibraryType(str, enum.Enum):
    """Document library types"""
    MASTER_BOM = "master_bom"
    PROCESSING_FILES = "processing_files"
    REPORTS = "reports"
    SHARED_DOCUMENTS = "shared_documents"
    TEMPLATES = "templates"
    QUALITY_DOCS = "quality_docs"


class DocumentStatus(str, enum.Enum):
    """Document status for workflow"""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    REJECTED = "rejected"


class PermissionLevel(str, enum.Enum):
    """Permission levels for documents"""
    READ = "read"
    CONTRIBUTE = "contribute"
    EDIT = "edit"
    FULL_CONTROL = "full_control"
    OWNER = "owner"


class DocumentLibrary(Base):
    """Document Library - like SharePoint Document Library"""
    __tablename__ = "document_libraries"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    library_type = Column(Enum(DocumentLibraryType), nullable=False)
    
    # Library settings
    enable_versioning = Column(Boolean, default=True)
    enable_approval = Column(Boolean, default=False)
    enable_checkout = Column(Boolean, default=True)
    max_file_size = Column(Integer, default=104857600)  # 100MB
    allowed_file_types = Column(JSON)  # List of allowed extensions
    
    # Metadata
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    documents = relationship("Document", back_populates="library", cascade="all, delete-orphan")
    permissions = relationship("DocumentLibraryPermission", back_populates="library", cascade="all, delete-orphan")
    creator = relationship("User", foreign_keys=[created_by])


class Document(Base):
    """Document - individual files in document libraries"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    library_id = Column(Integer, ForeignKey("document_libraries.id"), nullable=False)
    
    # Document info
    name = Column(String(255), nullable=False, index=True)
    title = Column(String(255))
    description = Column(Text)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)
    content_type = Column(String(100))
    
    # Document status and workflow
    status = Column(Enum(DocumentStatus), default=DocumentStatus.DRAFT)
    is_checked_out = Column(Boolean, default=False)
    checked_out_by = Column(Integer, ForeignKey("users.id"))
    checked_out_at = Column(DateTime(timezone=True))
    
    # Version info
    version_major = Column(Integer, default=1)
    version_minor = Column(Integer, default=0)
    version_label = Column(String(50))
    is_current_version = Column(Boolean, default=True)
    parent_document_id = Column(Integer, ForeignKey("documents.id"))
    
    # Metadata
    tags = Column(JSON)  # List of tags
    custom_metadata = Column(JSON)  # Custom fields
    
    # Audit fields
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    modified_by = Column(Integer, ForeignKey("users.id"))
    modified_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    library = relationship("DocumentLibrary", back_populates="documents")
    creator = relationship("User", foreign_keys=[created_by])
    modifier = relationship("User", foreign_keys=[modified_by])
    checked_out_user = relationship("User", foreign_keys=[checked_out_by])
    parent_document = relationship("Document", remote_side=[id])
    versions = relationship("Document", remote_side=[parent_document_id])
    comments = relationship("DocumentComment", back_populates="document", cascade="all, delete-orphan")
    permissions = relationship("DocumentPermission", back_populates="document", cascade="all, delete-orphan")


class DocumentLibraryPermission(Base):
    """Permissions for document libraries"""
    __tablename__ = "document_library_permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    library_id = Column(Integer, ForeignKey("document_libraries.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    role = Column(String(50))  # For role-based permissions
    permission_level = Column(Enum(PermissionLevel), nullable=False)
    
    # Metadata
    granted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    library = relationship("DocumentLibrary", back_populates="permissions")
    user = relationship("User", foreign_keys=[user_id])
    granter = relationship("User", foreign_keys=[granted_by])


class DocumentPermission(Base):
    """Permissions for individual documents"""
    __tablename__ = "document_permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    role = Column(String(50))  # For role-based permissions
    permission_level = Column(Enum(PermissionLevel), nullable=False)
    
    # Metadata
    granted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="permissions")
    user = relationship("User", foreign_keys=[user_id])
    granter = relationship("User", foreign_keys=[granted_by])


class DocumentComment(Base):
    """Comments on documents - like SharePoint comments"""
    __tablename__ = "document_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    parent_comment_id = Column(Integer, ForeignKey("document_comments.id"))
    
    # Comment content
    content = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    
    # Metadata
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="comments")
    author = relationship("User", foreign_keys=[created_by])
    parent_comment = relationship("DocumentComment", remote_side=[id])
    replies = relationship("DocumentComment", remote_side=[parent_comment_id])


class DocumentActivity(Base):
    """Activity log for documents - audit trail"""
    __tablename__ = "document_activities"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    library_id = Column(Integer, ForeignKey("document_libraries.id"), nullable=False)
    
    # Activity details
    activity_type = Column(String(50), nullable=False)  # created, modified, checked_out, etc.
    description = Column(Text)
    old_values = Column(JSON)  # Previous values for changes
    new_values = Column(JSON)  # New values for changes
    
    # User and timestamp
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Additional context
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    # Relationships
    document = relationship("Document")
    library = relationship("DocumentLibrary")
    user = relationship("User")


class DocumentShare(Base):
    """Document sharing links - like SharePoint sharing"""
    __tablename__ = "document_shares"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # Share details
    share_token = Column(String(255), unique=True, nullable=False, index=True)
    share_type = Column(String(20), nullable=False)  # link, email, internal
    permission_level = Column(Enum(PermissionLevel), nullable=False)
    
    # Access control
    password_protected = Column(Boolean, default=False)
    password_hash = Column(String(255))
    expires_at = Column(DateTime(timezone=True))
    max_downloads = Column(Integer)
    download_count = Column(Integer, default=0)
    
    # Metadata
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_accessed = Column(DateTime(timezone=True))
    
    # Relationships
    document = relationship("Document")
    creator = relationship("User")
