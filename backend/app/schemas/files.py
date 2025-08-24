"""
FlowForge ETL System - File Processing Schemas
Pydantic schemas for file upload and processing operations
"""

from typing import List, Dict, Optional, Any
from datetime import datetime
from pydantic import BaseModel, validator
from app.models.processing_job import JobStatus


class FileValidationResult(BaseModel):
    """Schema for file validation results"""
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    file_info: Dict[str, Any] = {}


class PartNumberDetection(BaseModel):
    """Schema for part number column detection"""
    detected_column: str
    sample_values: List[str]
    confidence: float = 1.0


class ProcessingJobCreate(BaseModel):
    """Schema for creating processing jobs"""
    master_bom_id: int
    selected_project: str
    part_number_column: str


class ProcessingJobBase(BaseModel):
    """Base schema for processing jobs"""
    job_id: str
    original_filename: str
    selected_project: str
    part_number_column: str
    status: JobStatus


class ProcessingJob(ProcessingJobBase):
    """Schema for processing job responses"""
    id: int
    file_size: int
    progress_percentage: float
    current_step: Optional[str] = None
    total_rows: Optional[int] = None
    matched_rows: Optional[int] = None
    unmatched_rows: Optional[int] = None
    error_rows: Optional[int] = None
    error_message: Optional[str] = None
    user_id: int
    master_bom_id: int
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ProcessedResult(BaseModel):
    """Schema for processed result responses"""
    id: int
    result_id: str
    filename: str
    file_size: int
    match_stats: Dict[str, Any]
    download_count: int
    job_id: int
    created_at: datetime
    expires_at: Optional[datetime] = None
    last_downloaded: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class FileUploadResponse(BaseModel):
    """Schema for file upload responses"""
    job: ProcessingJob
    message: str
