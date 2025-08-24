"""
FlowForge ETL System - Master BOM Schemas
Pydantic schemas for Master BOM operations
"""

from typing import List, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, validator


class MasterBOMPartBase(BaseModel):
    """Base schema for Master BOM parts"""
    part_number: str
    part_description: Optional[str] = None
    category: Optional[str] = None
    manufacturer: Optional[str] = None
    unit_price: Optional[float] = None


class MasterBOMPartCreate(MasterBOMPartBase):
    """Schema for creating Master BOM parts"""
    project_values: Dict[str, str] = {}


class MasterBOMPartUpdate(BaseModel):
    """Schema for updating Master BOM parts"""
    part_description: Optional[str] = None
    category: Optional[str] = None
    manufacturer: Optional[str] = None
    unit_price: Optional[float] = None
    project_values: Optional[Dict[str, str]] = None


class MasterBOMPart(MasterBOMPartBase):
    """Schema for Master BOM part responses"""
    id: int
    project_values: Dict[str, str]
    master_bom_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MasterBOMBase(BaseModel):
    """Base schema for Master BOM"""
    filename: str
    upload_notes: Optional[str] = None


class MasterBOMCreate(MasterBOMBase):
    """Schema for creating Master BOM"""
    pass


class MasterBOMUpdate(BaseModel):
    """Schema for updating Master BOM"""
    upload_notes: Optional[str] = None


class MasterBOM(MasterBOMBase):
    """Schema for Master BOM responses"""
    id: int
    original_filename: str
    version: int
    file_path: str
    file_size: int
    total_parts: int
    projects: List[str]
    uploaded_by: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MasterBOMWithParts(MasterBOM):
    """Schema for Master BOM with parts included"""
    parts: List[MasterBOMPart] = []


class MasterBOMUploadResponse(BaseModel):
    """Schema for Master BOM upload response"""
    master_bom: MasterBOM
    validation_results: Dict[str, any]
    processing_summary: Dict[str, any]


class MasterBOMValidation(BaseModel):
    """Schema for Master BOM validation results"""
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    detected_projects: List[str] = []
    total_parts: int = 0
    duplicate_parts: List[str] = []


class ProjectValueRequest(BaseModel):
    """Schema for requesting project values"""
    project_name: str
    part_numbers: List[str]


class ProjectValueResponse(BaseModel):
    """Schema for project value responses"""
    project_name: str
    values: Dict[str, str]  # part_number -> value mapping
