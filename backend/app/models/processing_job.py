"""
FlowForge ETL System - Processing Job Models
SQLAlchemy models for file processing jobs and results
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON, Float, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class JobStatus(str, enum.Enum):
    """Processing job status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProcessingJob(Base):
    """
    File processing job model
    Tracks the status and progress of file enrichment operations
    """
    __tablename__ = "processing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(36), unique=True, index=True, nullable=False)  # UUID
    
    # File information
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    
    # Processing configuration
    selected_project = Column(String(255), nullable=False)
    part_number_column = Column(String(100), nullable=False)
    
    # Status and progress
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    progress_percentage = Column(Float, default=0.0, nullable=False)
    current_step = Column(String(255), nullable=True)
    
    # Results metadata
    total_rows = Column(Integer, nullable=True)
    matched_rows = Column(Integer, nullable=True)
    unmatched_rows = Column(Integer, nullable=True)
    error_rows = Column(Integer, nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    master_bom_id = Column(Integer, ForeignKey("master_boms.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="processing_jobs")
    master_bom = relationship("MasterBOM", back_populates="processing_jobs")
    results = relationship("ProcessedResult", back_populates="processing_job", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ProcessingJob(id={self.id}, job_id='{self.job_id}', status='{self.status}')>"

    @property
    def is_completed(self) -> bool:
        """Check if job is completed (successfully or with failure)"""
        return self.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]

    @property
    def match_rate(self) -> float:
        """Calculate match rate percentage"""
        if not self.total_rows or self.total_rows == 0:
            return 0.0
        return (self.matched_rows or 0) / self.total_rows * 100

    @property
    def processing_time_seconds(self) -> float:
        """Calculate processing time in seconds"""
        if not self.started_at:
            return 0.0
        end_time = self.completed_at or func.now()
        return (end_time - self.started_at).total_seconds()


class ProcessedResult(Base):
    """
    Processed file results model
    Stores the enriched data and download information
    """
    __tablename__ = "processed_results"

    id = Column(Integer, primary_key=True, index=True)
    result_id = Column(String(36), unique=True, index=True, nullable=False)  # UUID
    
    # Result file information
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    download_count = Column(Integer, default=0, nullable=False)
    
    # Statistics
    match_stats = Column(JSON, nullable=False, default=dict)
    
    # Foreign Keys
    job_id = Column(Integer, ForeignKey("processing_jobs.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Optional expiration
    last_downloaded = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    processing_job = relationship("ProcessingJob", back_populates="results")

    def __repr__(self):
        return f"<ProcessedResult(id={self.id}, result_id='{self.result_id}', filename='{self.filename}')>"

    @property
    def is_expired(self) -> bool:
        """Check if result file has expired"""
        if not self.expires_at:
            return False
        return func.now() > self.expires_at
