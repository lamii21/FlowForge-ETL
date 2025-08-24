"""
FlowForge ETL System - Master BOM Models
SQLAlchemy models for Master Bill of Materials management
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class MasterBOM(Base):
    """
    Master Bill of Materials model
    Stores uploaded BOM files with versioning
    """
    __tablename__ = "master_boms"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    version = Column(Integer, default=1, nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    
    # Metadata
    total_parts = Column(Integer, nullable=False, default=0)
    projects = Column(JSON, nullable=False, default=list)  # List of project names from headers
    upload_notes = Column(Text, nullable=True)
    
    # Foreign Keys
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    uploaded_by_user = relationship("User", back_populates="master_boms")
    parts = relationship("MasterBOMPart", back_populates="master_bom", cascade="all, delete-orphan")
    processing_jobs = relationship("ProcessingJob", back_populates="master_bom")

    def __repr__(self):
        return f"<MasterBOM(id={self.id}, filename='{self.filename}', version={self.version})>"


class MasterBOMPart(Base):
    """
    Individual parts within a Master BOM
    Stores part numbers and their project-specific values
    """
    __tablename__ = "master_bom_parts"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String(255), nullable=False, index=True)
    part_description = Column(Text, nullable=True)
    
    # Project-specific values stored as JSON
    # Format: {"project1": "value1", "project2": "value2", ...}
    project_values = Column(JSON, nullable=False, default=dict)
    
    # Additional part metadata
    category = Column(String(100), nullable=True)
    manufacturer = Column(String(255), nullable=True)
    unit_price = Column(Float, nullable=True)
    
    # Foreign Keys
    master_bom_id = Column(Integer, ForeignKey("master_boms.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    master_bom = relationship("MasterBOM", back_populates="parts")

    def __repr__(self):
        return f"<MasterBOMPart(id={self.id}, part_number='{self.part_number}')>"

    def get_project_value(self, project_name: str) -> str:
        """Get value for a specific project"""
        return self.project_values.get(project_name, "")

    def set_project_value(self, project_name: str, value: str):
        """Set value for a specific project"""
        if self.project_values is None:
            self.project_values = {}
        self.project_values[project_name] = value
