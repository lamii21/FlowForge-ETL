"""
FlowForge ETL - API Endpoints for File Processing
RESTful API endpoints for the ETL pipeline
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.responses import FileResponse
from typing import Optional, List, Dict, Any
import tempfile
import os
import json
from pathlib import Path

from app.services.file_processor import (
    FlowForgeETLProcessor, ProcessingConfig, ProcessingResult,
    create_etl_processor, get_file_info, quick_process_file
)

router = APIRouter(prefix="/api/etl", tags=["ETL Processing"])

# Global processor instance
etl_processor = create_etl_processor("uploads/processed")


@router.post("/upload-preview")
async def upload_file_preview(
    file: UploadFile = File(...),
    sheet_name: Optional[str] = Form(None),
    sample_size: int = Form(10)
):
    """Upload file and get preview without processing"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name
    
    try:
        # Get file preview
        preview = etl_processor.get_file_preview(tmp_file_path, sheet_name, sample_size)
        
        return {
            "success": True,
            "filename": file.filename,
            "preview": preview.to_dict(),
            "suggested_config": etl_processor.create_default_config(tmp_file_path).to_dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing file: {str(e)}")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)


@router.post("/process-file")
async def process_file(
    file: UploadFile = File(...),
    config: str = Form(...)  # JSON string of ProcessingConfig
):
    """Process file with specified configuration"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    try:
        # Parse configuration
        config_dict = json.loads(config)
        processing_config = ProcessingConfig(**config_dict)
    except (json.JSONDecodeError, TypeError) as e:
        raise HTTPException(status_code=400, detail=f"Invalid configuration: {str(e)}")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name
    
    try:
        # Process file
        result = etl_processor.process_file(tmp_file_path, processing_config)
        
        return {
            "success": True,
            "filename": file.filename,
            "result": result.to_dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)


@router.post("/quick-process")
async def quick_process(file: UploadFile = File(...)):
    """Quick process file with default configuration"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name
    
    try:
        # Quick process with default config
        result = quick_process_file(tmp_file_path, "uploads/processed")
        
        return {
            "success": True,
            "filename": file.filename,
            "result": result.to_dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)


@router.get("/download/{file_type}/{filename}")
async def download_processed_file(file_type: str, filename: str):
    """Download processed file"""
    if file_type not in ["csv", "excel", "json", "log"]:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    file_path = Path("uploads/processed") / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type
    media_types = {
        "csv": "text/csv",
        "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "json": "application/json",
        "log": "application/json"
    }
    
    return FileResponse(
        path=str(file_path),
        media_type=media_types.get(file_type, "application/octet-stream"),
        filename=filename
    )


@router.get("/processing-history")
async def get_processing_history():
    """Get list of processed files"""
    processed_dir = Path("uploads/processed")
    
    if not processed_dir.exists():
        return {"files": []}
    
    files = []
    for file_path in processed_dir.iterdir():
        if file_path.is_file():
            stat = file_path.stat()
            files.append({
                "filename": file_path.name,
                "size": stat.st_size,
                "created": stat.st_ctime,
                "type": file_path.suffix[1:] if file_path.suffix else "unknown"
            })
    
    # Sort by creation time (newest first)
    files.sort(key=lambda x: x["created"], reverse=True)
    
    return {"files": files}


@router.delete("/cleanup")
async def cleanup_processed_files():
    """Clean up old processed files"""
    processed_dir = Path("uploads/processed")
    
    if not processed_dir.exists():
        return {"message": "No files to clean up"}
    
    deleted_count = 0
    for file_path in processed_dir.iterdir():
        if file_path.is_file():
            file_path.unlink()
            deleted_count += 1
    
    return {"message": f"Deleted {deleted_count} files"}


@router.get("/supported-formats")
async def get_supported_formats():
    """Get list of supported file formats"""
    return {
        "formats": [
            {
                "name": "CSV",
                "extensions": [".csv"],
                "description": "Comma-separated values"
            },
            {
                "name": "Excel",
                "extensions": [".xlsx", ".xls"],
                "description": "Microsoft Excel spreadsheet"
            },
            {
                "name": "JSON",
                "extensions": [".json"],
                "description": "JavaScript Object Notation"
            }
        ]
    }


@router.get("/config-template")
async def get_config_template():
    """Get ProcessingConfig template with all available options"""
    return {
        "template": ProcessingConfig().to_dict(),
        "descriptions": {
            "selected_sheet": "Sheet name for Excel files (optional)",
            "selected_columns": "List of columns to include (optional)",
            "excluded_columns": "List of columns to exclude (optional)",
            "standardize_column_names": "Convert column names to lowercase with underscores",
            "handle_missing_values": "Enable missing value handling",
            "missing_value_strategy": "Strategy: fill_na, drop_rows, fill_zero, fill_custom",
            "custom_fill_value": "Custom value for fill_custom strategy",
            "normalize_data": "Trim whitespace and standardize formats",
            "remove_duplicates": "Remove duplicate rows",
            "trim_whitespace": "Trim whitespace from string columns",
            "master_dataset_path": "Path to master dataset for lookup",
            "lookup_key_column": "Column name for lookup key in input data",
            "master_key_column": "Column name for lookup key in master dataset",
            "required_columns": "List of required column names",
            "numeric_columns": "List of columns that should be numeric",
            "date_columns": "List of columns that should be dates"
        }
    }
