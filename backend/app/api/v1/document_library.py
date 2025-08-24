"""
Document Library API Endpoints - SharePoint-like functionality
RESTful API for document libraries, file operations, and collaboration
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.document_library import (
    DocumentLibrary, Document, DocumentLibraryType, DocumentStatus, PermissionLevel
)
from app.services.document_library_service import DocumentLibraryService
from app.schemas.document_library import (
    DocumentLibraryCreate, DocumentLibraryResponse, DocumentResponse,
    DocumentLibraryPermissionCreate, DocumentCommentCreate, DocumentCommentResponse
)

router = APIRouter()


# Document Library Endpoints

@router.post("/libraries", response_model=DocumentLibraryResponse)
async def create_library(
    library_data: DocumentLibraryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new document library"""
    service = DocumentLibraryService(db)
    
    library = service.create_library(
        name=library_data.name,
        description=library_data.description,
        library_type=library_data.library_type,
        user_id=current_user.id,
        settings_config=library_data.settings
    )
    
    return DocumentLibraryResponse.from_orm(library)


@router.get("/libraries", response_model=List[DocumentLibraryResponse])
async def get_libraries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all libraries accessible to current user"""
    service = DocumentLibraryService(db)
    libraries = service.get_libraries(current_user.id)
    
    return [DocumentLibraryResponse.from_orm(lib) for lib in libraries]


@router.get("/libraries/{library_id}", response_model=DocumentLibraryResponse)
async def get_library(
    library_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific library details"""
    service = DocumentLibraryService(db)
    library = service.get_library(library_id, current_user.id)
    
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found"
        )
    
    return DocumentLibraryResponse.from_orm(library)


# Document Endpoints

@router.post("/libraries/{library_id}/documents", response_model=DocumentResponse)
async def upload_document(
    library_id: int,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # JSON string of tags
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a new document to library"""
    service = DocumentLibraryService(db)
    
    # Parse tags if provided
    tag_list = []
    if tags:
        try:
            import json
            tag_list = json.loads(tags)
        except:
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
    
    document = await service.upload_document(
        library_id=library_id,
        file=file,
        user_id=current_user.id,
        title=title,
        description=description,
        tags=tag_list
    )
    
    return DocumentResponse.from_orm(document)


@router.get("/libraries/{library_id}/documents", response_model=List[DocumentResponse])
async def get_documents(
    library_id: int,
    status_filter: Optional[DocumentStatus] = Query(None),
    search: Optional[str] = Query(None),
    tags: Optional[str] = Query(None),  # Comma-separated tags
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get documents from library with filtering"""
    service = DocumentLibraryService(db)
    
    # Parse tags if provided
    tag_list = []
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
    
    documents = service.get_documents(
        library_id=library_id,
        user_id=current_user.id,
        status_filter=status_filter,
        search=search,
        tags=tag_list,
        limit=limit,
        offset=offset
    )
    
    return [DocumentResponse.from_orm(doc) for doc in documents]


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific document details"""
    service = DocumentLibraryService(db)
    
    # Check permission
    if not service.check_document_permission(document_id, current_user.id, PermissionLevel.READ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )
    
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentResponse.from_orm(document)


@router.post("/documents/{document_id}/checkout", response_model=DocumentResponse)
async def checkout_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check out document for editing"""
    service = DocumentLibraryService(db)
    document = service.checkout_document(document_id, current_user.id)
    
    return DocumentResponse.from_orm(document)


class CheckinRequest(BaseModel):
    comment: Optional[str] = None
    major_version: bool = False


@router.post("/documents/{document_id}/checkin", response_model=DocumentResponse)
async def checkin_document(
    document_id: int,
    checkin_data: CheckinRequest,
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check in document with optional new version"""
    service = DocumentLibraryService(db)
    
    document = service.checkin_document(
        document_id=document_id,
        user_id=current_user.id,
        file=file,
        comment=checkin_data.comment,
        major_version=checkin_data.major_version
    )
    
    return DocumentResponse.from_orm(document)


@router.post("/documents/{document_id}/discard-checkout")
async def discard_checkout(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Discard checkout without saving changes"""
    service = DocumentLibraryService(db)
    
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check if user has it checked out
    if not document.is_checked_out or document.checked_out_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not checked out by you"
        )
    
    # Discard checkout
    document.is_checked_out = False
    document.checked_out_by = None
    document.checked_out_at = None
    
    db.commit()
    
    # Log activity
    service.log_activity(
        document_id, document.library_id, current_user.id,
        "checkout_discarded",
        f"Checkout discarded for document '{document.name}'"
    )
    
    return {"message": "Checkout discarded successfully"}


# Permission Management

@router.post("/libraries/{library_id}/permissions")
async def grant_library_permission(
    library_id: int,
    permission_data: DocumentLibraryPermissionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Grant permission to library"""
    service = DocumentLibraryService(db)
    
    # Check if current user has permission to grant permissions
    if not service.check_library_permission(library_id, current_user.id, PermissionLevel.FULL_CONTROL):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to grant library access"
        )
    
    permission = service.grant_library_permission(
        library_id=library_id,
        user_id=permission_data.user_id,
        permission_level=permission_data.permission_level,
        granted_by=current_user.id
    )
    
    return {"message": "Permission granted successfully"}


# Comments

@router.post("/documents/{document_id}/comments", response_model=DocumentCommentResponse)
async def add_comment(
    document_id: int,
    comment_data: DocumentCommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add comment to document"""
    service = DocumentLibraryService(db)
    
    # Check permission
    if not service.check_document_permission(document_id, current_user.id, PermissionLevel.READ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )
    
    from app.models.document_library import DocumentComment
    
    comment = DocumentComment(
        document_id=document_id,
        content=comment_data.content,
        parent_comment_id=comment_data.parent_comment_id,
        created_by=current_user.id
    )
    
    db.add(comment)
    db.commit()
    db.refresh(comment)
    
    # Log activity
    service.log_activity(
        document_id, None, current_user.id,
        "comment_added",
        f"Comment added to document"
    )
    
    return DocumentCommentResponse.from_orm(comment)


@router.get("/documents/{document_id}/comments", response_model=List[DocumentCommentResponse])
async def get_comments(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get comments for document"""
    service = DocumentLibraryService(db)
    
    # Check permission
    if not service.check_document_permission(document_id, current_user.id, PermissionLevel.READ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )
    
    from app.models.document_library import DocumentComment
    
    comments = db.query(DocumentComment).filter(
        DocumentComment.document_id == document_id
    ).order_by(DocumentComment.created_at.desc()).all()
    
    return [DocumentCommentResponse.from_orm(comment) for comment in comments]


# File Download

@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download document file"""
    service = DocumentLibraryService(db)
    
    # Check permission
    if not service.check_document_permission(document_id, current_user.id, PermissionLevel.READ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )
    
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    import os
    from fastapi.responses import FileResponse
    
    file_path = os.path.join(service.storage_path, document.file_path)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    # Log activity
    service.log_activity(
        document_id, document.library_id, current_user.id,
        "document_downloaded",
        f"Document '{document.name}' downloaded"
    )
    
    return FileResponse(
        path=file_path,
        filename=document.name,
        media_type=document.content_type
    )
