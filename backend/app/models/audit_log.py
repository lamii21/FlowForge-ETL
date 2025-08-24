"""
FlowForge ETL System - Audit Log Model
SQLAlchemy model for comprehensive audit logging
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class AuditLog(Base):
    """
    Audit log model for tracking all system activities
    Provides comprehensive audit trail for compliance and monitoring
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    
    # Action information
    action = Column(String(100), nullable=False, index=True)  # e.g., "file_upload", "user_login", "bom_delete"
    resource_type = Column(String(50), nullable=True)  # e.g., "user", "master_bom", "processing_job"
    resource_id = Column(String(50), nullable=True)  # ID of the affected resource
    
    # Request information
    method = Column(String(10), nullable=True)  # HTTP method
    endpoint = Column(String(255), nullable=True)  # API endpoint
    ip_address = Column(String(45), nullable=True)  # IPv4/IPv6 address
    user_agent = Column(Text, nullable=True)  # Browser/client information
    
    # Result information
    status_code = Column(Integer, nullable=True)  # HTTP status code
    success = Column(String(10), nullable=False, default="true")  # "true", "false", "partial"
    
    # Additional context
    description = Column(Text, nullable=True)  # Human-readable description
    metadata = Column(JSON, nullable=True)  # Additional structured data
    
    # Error information (if applicable)
    error_message = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)
    
    # Performance metrics
    processing_time_ms = Column(Integer, nullable=True)  # Processing time in milliseconds
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for system actions
    
    # Timestamps
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog(id={self.id}, action='{self.action}', user_id={self.user_id})>"

    @classmethod
    def create_log(
        cls,
        action: str,
        user_id: int = None,
        resource_type: str = None,
        resource_id: str = None,
        description: str = None,
        metadata: dict = None,
        success: str = "true",
        error_message: str = None,
        **kwargs
    ):
        """
        Factory method to create audit log entries
        """
        return cls(
            action=action,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
            metadata=metadata,
            success=success,
            error_message=error_message,
            **kwargs
        )

    @property
    def is_success(self) -> bool:
        """Check if the logged action was successful"""
        return self.success == "true"

    @property
    def is_error(self) -> bool:
        """Check if the logged action resulted in an error"""
        return self.success == "false"
