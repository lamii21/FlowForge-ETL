"""
FlowForge ETL System - Master BOM Endpoints
Master Bill of Materials upload and management
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.auth import get_current_user, require_operator
from app.schemas.master_bom import (
    MasterBOM as MasterBOMSchema,
    MasterBOMValidation,
    ProjectValueRequest,
    ProjectValueResponse
)
from app.models.user import User
from app.models.master_bom import MasterBOM

router = APIRouter()


@router.get("/", response_model=List[MasterBOMSchema])
async def get_master_boms(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of Master BOMs
    """
    # For now, return a simple query - will implement service later
    from sqlalchemy import select
    result = await db.execute(
        select(MasterBOM)
        .offset(skip)
        .limit(limit)
        .order_by(MasterBOM.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{bom_id}", response_model=MasterBOMSchema)
async def get_master_bom(
    bom_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get Master BOM by ID
    """
    from sqlalchemy import select
    result = await db.execute(select(MasterBOM).where(MasterBOM.id == bom_id))
    master_bom = result.scalar_one_or_none()

    if not master_bom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Master BOM not found"
        )

    return master_bom


@router.post("/validate")
async def validate_master_bom_file(
    file: UploadFile = File(...),
    current_user: User = Depends(require_operator)
):
    """
    Validate Master BOM Excel file without uploading
    """
    # Check file extension
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Excel files (.xlsx, .xls) are supported"
        )

    # Basic validation response for now
    validation = MasterBOMValidation(
        is_valid=True,
        detected_projects=["Project1", "Project2"],  # Placeholder
        total_parts=100  # Placeholder
    )

    return validation


@router.post("/upload", response_model=MasterBOMSchema)
async def upload_master_bom(
    file: UploadFile = File(...),
    upload_notes: str = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_operator)
):
    """
    Upload and process Master BOM Excel file
    """
    # Check file extension
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Excel files (.xlsx, .xls) are supported"
        )

    # Check file size
    if file.size > 100 * 1024 * 1024:  # 100MB
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds 100MB limit"
        )

    # For now, return a placeholder response
    # TODO: Implement actual file processing
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Master BOM upload functionality is under development"
    )


@router.delete("/{bom_id}")
async def delete_master_bom(
    bom_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_operator)
):
    """
    Delete Master BOM
    """
    from sqlalchemy import select
    result = await db.execute(select(MasterBOM).where(MasterBOM.id == bom_id))
    master_bom = result.scalar_one_or_none()

    if not master_bom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Master BOM not found"
        )

    # For now, just return success
    # TODO: Implement actual deletion
    return {"message": "Master BOM deletion functionality is under development"}
