#!/usr/bin/env python3
"""
FlowForge ETL Complete Backend System
Production-ready FastAPI server with full BOM processing capabilities
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import pandas as pd
import io
import json
import os
import csv
import openpyxl
from typing import List, Optional, Dict, Any
import time
import uuid
import hashlib
import logging
import asyncio
from datetime import datetime, timedelta
import re
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="FlowForge ETL System",
    description="Enterprise-grade Excel and CSV component enrichment system for manufacturing organizations",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Security
security = HTTPBearer()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("exports", exist_ok=True)
os.makedirs("logs", exist_ok=True)

# Enhanced in-memory storage with persistence
class DataStore:
    def __init__(self):
        self.master_bom_data = []
        self.processing_jobs = {}
        self.vlookup_results = {}
        self.system_logs = []
        self.active_sessions = {}
        self.users = {
            "admin@yazaki.com": {
                "id": "admin-001",
                "name": "Admin User",
                "email": "admin@yazaki.com",
                "role": "admin",
                "status": "active",
                "password": self._hash_password("admin123"),
                "created_at": datetime.now().isoformat(),
                "last_login": None,
                "permissions": ["read", "write", "delete", "admin"]
            },
            "operator@yazaki.com": {
                "id": "operator-001",
                "name": "Operator User",
                "email": "operator@yazaki.com",
                "role": "operator",
                "status": "active",
                "password": self._hash_password("operator123"),
                "created_at": datetime.now().isoformat(),
                "last_login": None,
                "permissions": ["read", "write"]
            }
        }
        self.project_columns = []
        self.file_metadata = {}

    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return self._hash_password(password) == hashed

    def log_activity(self, user_id: str, action: str, details: str = ""):
        """Log user activity"""
        log_entry = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "action": action,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "ip_address": "127.0.0.1"  # In production, get real IP
        }
        self.system_logs.append(log_entry)
        logger.info(f"Activity: {user_id} - {action} - {details}")

# Global data store
data_store = DataStore()

# Authentication functions
def create_access_token(user_data: dict) -> str:
    """Create access token for user"""
    token_data = {
        "user_id": user_data["id"],
        "email": user_data["email"],
        "role": user_data["role"],
        "exp": (datetime.now() + timedelta(hours=8)).isoformat()
    }
    token = hashlib.sha256(json.dumps(token_data, sort_keys=True).encode()).hexdigest()
    data_store.active_sessions[token] = token_data
    return token

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify access token and return user data"""
    token = credentials.credentials
    session_data = data_store.active_sessions.get(token)

    if not session_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Check expiration
    exp_time = datetime.fromisoformat(session_data["exp"])
    if datetime.now() > exp_time:
        del data_store.active_sessions[token]
        raise HTTPException(status_code=401, detail="Token expired")

    return session_data

def get_current_user(token_data: dict = Depends(verify_token)) -> dict:
    """Get current user from token"""
    user = data_store.users.get(token_data["email"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def permission_checker(user: dict = Depends(get_current_user)) -> dict:
        if permission not in user.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Permission '{permission}' required")
        return user
    return permission_checker

# Utility functions
def clean_part_number(part_number: str) -> str:
    """Clean and standardize part number"""
    if not part_number:
        return ""
    return re.sub(r'[^A-Z0-9]', '', str(part_number).upper())

def detect_file_encoding(content: bytes) -> str:
    """Detect file encoding"""
    try:
        content.decode('utf-8')
        return 'utf-8'
    except UnicodeDecodeError:
        try:
            content.decode('latin-1')
            return 'latin-1'
        except UnicodeDecodeError:
            return 'utf-8'  # Default fallback

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "FlowForge ETL System API",
        "status": "running",
        "version": "2.0.0",
        "features": [
            "Master BOM Management",
            "New BOM Processing",
            "VLOOKUP Analysis",
            "Data Cleaning",
            "Export Capabilities",
            "User Management",
            "Activity Logging"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "FlowForge ETL System",
        "version": "1.0.0",
        "timestamp": time.time()
    }

# Authentication endpoints
@app.post("/api/v1/auth/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    """Enhanced user login with activity logging"""
    try:
        user = data_store.users.get(email)
        if not user or not data_store.verify_password(password, user["password"]):
            data_store.log_activity("unknown", "failed_login", f"Failed login attempt for {email}")
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if user["status"] != "active":
            data_store.log_activity(user["id"], "blocked_login", "Login attempt on inactive account")
            raise HTTPException(status_code=401, detail="Account is not active")

        # Create access token
        token = create_access_token(user)

        # Update last login
        user["last_login"] = datetime.now().isoformat()

        # Log successful login
        data_store.log_activity(user["id"], "login", f"Successful login from {request.client.host if request.client else 'unknown'}")

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 28800,  # 8 hours
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"],
                "permissions": user["permissions"],
                "last_login": user["last_login"]
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Login failed")

@app.post("/api/v1/auth/logout")
async def logout(user: dict = Depends(get_current_user), credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Enhanced user logout with session cleanup"""
    try:
        token = credentials.credentials
        if token in data_store.active_sessions:
            del data_store.active_sessions[token]

        data_store.log_activity(user["id"], "logout", "User logged out")
        return {"message": "Logged out successfully"}
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return {"message": "Logout completed"}

@app.get("/api/v1/auth/me")
async def get_current_user_info(user: dict = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "permissions": user["permissions"],
        "status": user["status"],
        "last_login": user["last_login"]
    }

# Enhanced file upload endpoints
@app.post("/api/v1/files/upload")
async def upload_file(
    file: UploadFile = File(...),
    file_type: str = Form(...),
    user: dict = Depends(require_permission("write"))
):
    """Enhanced file upload with validation and processing"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")

        # Check file size (100MB limit)
        content = await file.read()
        if len(content) > 100 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File too large (max 100MB)")

        # Validate file type
        allowed_extensions = ['.csv', '.xlsx', '.xls', '.txt', '.tsv']
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Unsupported file format. Allowed: {', '.join(allowed_extensions)}")

        # Detect encoding for text files
        encoding = detect_file_encoding(content)

        # Process file based on extension
        try:
            if file_ext == '.csv':
                df = pd.read_csv(io.StringIO(content.decode(encoding)))
            elif file_ext in ['.xlsx', '.xls']:
                df = pd.read_excel(io.BytesIO(content))
            elif file_ext in ['.txt', '.tsv']:
                separator = '\t' if file_ext == '.tsv' else ','
                df = pd.read_csv(io.StringIO(content.decode(encoding)), sep=separator)
            else:
                raise HTTPException(status_code=400, detail="Unsupported file format")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"File parsing error: {str(e)}")

        # Validate data
        if df.empty:
            raise HTTPException(status_code=400, detail="File is empty")

        if len(df.columns) == 0:
            raise HTTPException(status_code=400, detail="No columns found in file")

        # Convert to list format
        data = [df.columns.tolist()] + df.fillna('').values.tolist()

        # Store file
        file_path = f"uploads/{uuid.uuid4()}_{file.filename}"
        with open(file_path, "wb") as f:
            f.write(content)

        # Process based on file type
        if file_type == "master_bom":
            data_store.master_bom_data = data
            # Extract project columns (assuming columns 2+ are projects)
            if len(data[0]) > 1:
                data_store.project_columns = data[0][1:]  # Skip part number column
            data_store.log_activity(user["id"], "master_bom_upload", f"Uploaded {file.filename}")

        # Create processing job
        job_id = str(uuid.uuid4())
        job_data = {
            "id": job_id,
            "filename": file.filename,
            "file_type": file_type,
            "status": "completed",
            "rows": len(data) - 1,
            "columns": len(data[0]) if data else 0,
            "created_at": datetime.now().isoformat(),
            "created_by": user["id"],
            "file_path": file_path,
            "file_size": len(content),
            "encoding": encoding,
            "data": data
        }
        data_store.processing_jobs[job_id] = job_data

        # Store file metadata
        data_store.file_metadata[job_id] = {
            "original_name": file.filename,
            "size": len(content),
            "type": file_type,
            "uploaded_by": user["id"],
            "upload_time": datetime.now().isoformat()
        }

        data_store.log_activity(user["id"], "file_upload", f"Uploaded {file.filename} ({file_type})")

        return {
            "job_id": job_id,
            "filename": file.filename,
            "file_type": file_type,
            "status": "completed",
            "rows": len(data) - 1,
            "columns": len(data[0]) if data else 0,
            "file_size": len(content),
            "encoding": encoding,
            "preview": data[:6] if data else [],  # First 5 rows + header
            "project_columns": data_store.project_columns if file_type == "master_bom" else None
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"File processing error: {str(e)}")

@app.get("/api/v1/files/jobs/{job_id}")
async def get_job_status(job_id: str, user: dict = Depends(get_current_user)):
    """Get processing job status"""
    job = data_store.processing_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job

@app.get("/api/v1/files/jobs")
async def list_jobs(user: dict = Depends(get_current_user)):
    """List all processing jobs"""
    jobs = []
    for job_id, job in data_store.processing_jobs.items():
        jobs.append({
            "id": job["id"],
            "filename": job["filename"],
            "file_type": job["file_type"],
            "status": job["status"],
            "rows": job["rows"],
            "columns": job["columns"],
            "created_at": job["created_at"],
            "created_by": job.get("created_by", "unknown")
        })

    return {"jobs": jobs, "total": len(jobs)}

@app.delete("/api/v1/files/jobs/{job_id}")
async def delete_job(job_id: str, user: dict = Depends(require_permission("delete"))):
    """Delete a processing job"""
    job = data_store.processing_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Delete file if exists
    if "file_path" in job and os.path.exists(job["file_path"]):
        os.remove(job["file_path"])

    # Remove from storage
    del data_store.processing_jobs[job_id]
    if job_id in data_store.file_metadata:
        del data_store.file_metadata[job_id]

    data_store.log_activity(user["id"], "job_delete", f"Deleted job {job_id}")

    return {"message": "Job deleted successfully"}

@app.post("/api/v1/files/clean")
async def clean_data(
    job_id: str = Form(...),
    part_number_column: Optional[int] = Form(0),
    user: dict = Depends(require_permission("write"))
):
    """Clean and standardize BOM data"""
    try:
        job = data_store.processing_jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        data = job["data"]
        if not data or len(data) < 2:
            raise HTTPException(status_code=400, detail="No data to clean")

        # Validate part number column
        if part_number_column >= len(data[0]):
            raise HTTPException(status_code=400, detail="Invalid part number column")

        cleaned_data = []
        cleaned_count = 0
        skipped_count = 0

        # Keep headers
        cleaned_data.append(data[0])

        # Clean data rows
        for i, row in enumerate(data[1:], 1):
            if not row or all(not cell or str(cell).strip() == '' for cell in row):
                skipped_count += 1
                continue

            cleaned_row = []
            for j, cell in enumerate(row):
                if j == part_number_column:
                    # Clean part number
                    cleaned_cell = clean_part_number(str(cell) if cell else "")
                    if not cleaned_cell:
                        skipped_count += 1
                        break
                    cleaned_row.append(cleaned_cell)
                else:
                    # Clean other cells
                    cleaned_cell = str(cell).strip() if cell else ""
                    cleaned_row.append(cleaned_cell)
            else:
                cleaned_data.append(cleaned_row)
                cleaned_count += 1

        # Create new job for cleaned data
        cleaned_job_id = str(uuid.uuid4())
        cleaned_job = {
            "id": cleaned_job_id,
            "filename": f"cleaned_{job['filename']}",
            "file_type": "cleaned_bom",
            "status": "completed",
            "rows": len(cleaned_data) - 1,
            "columns": len(cleaned_data[0]) if cleaned_data else 0,
            "created_at": datetime.now().isoformat(),
            "created_by": user["id"],
            "parent_job": job_id,
            "data": cleaned_data,
            "cleaning_stats": {
                "original_rows": len(data) - 1,
                "cleaned_rows": cleaned_count,
                "skipped_rows": skipped_count,
                "part_number_column": part_number_column
            }
        }
        data_store.processing_jobs[cleaned_job_id] = cleaned_job

        data_store.log_activity(user["id"], "data_cleaning", f"Cleaned {job['filename']}")

        return {
            "job_id": cleaned_job_id,
            "original_rows": len(data) - 1,
            "cleaned_rows": cleaned_count,
            "skipped_rows": skipped_count,
            "preview": cleaned_data[:6] if cleaned_data else []
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Data cleaning error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Data cleaning error: {str(e)}")

# Enhanced Master BOM endpoints
@app.get("/api/v1/master-bom")
async def get_master_bom(user: dict = Depends(get_current_user)):
    """Get master BOM data with metadata"""
    return {
        "data": data_store.master_bom_data,
        "rows": len(data_store.master_bom_data) - 1 if data_store.master_bom_data else 0,
        "columns": len(data_store.master_bom_data[0]) if data_store.master_bom_data else 0,
        "project_columns": data_store.project_columns,
        "loaded": len(data_store.master_bom_data) > 0
    }

@app.get("/api/v1/master-bom/preview")
async def get_master_bom_preview(user: dict = Depends(get_current_user)):
    """Get master BOM preview (first 10 rows)"""
    if not data_store.master_bom_data:
        raise HTTPException(status_code=404, detail="Master BOM not loaded")

    preview_data = data_store.master_bom_data[:11]  # Header + 10 rows
    return {
        "preview": preview_data,
        "total_rows": len(data_store.master_bom_data) - 1,
        "showing_rows": len(preview_data) - 1
    }

@app.post("/api/v1/master-bom/load-sample")
async def load_sample_master_bom(user: dict = Depends(require_permission("write"))):
    """Load comprehensive sample master BOM data"""

    # Enhanced sample data with more realistic components
    sample_data = [
        ["Part Number", "Project_Alpha", "Project_Beta", "Project_Gamma", "Project_Delta", "Project_Echo", "Description", "Category"],
        ["YZK-001-ABC", "D", "X", "", "D", "D", "Main Harness Assembly", "Harness"],
        ["YZK-002-DEF", "X", "D", "D", "", "X", "Secondary Connector", "Connector"],
        ["YZK-003-GHI", "D", "", "X", "D", "D", "Terminal Block", "Terminal"],
        ["YZK-004-JKL", "", "D", "D", "X", "", "Wire Bundle 1.5mm", "Wire"],
        ["YZK-005-MNO", "D", "D", "", "D", "D", "Protective Sleeve", "Protection"],
        ["YZK-006-PQR", "X", "", "D", "", "X", "Relay Socket", "Relay"],
        ["YZK-007-STU", "D", "X", "X", "D", "D", "Fuse Holder", "Fuse"],
        ["YZK-008-VWX", "", "D", "D", "D", "", "Ground Terminal", "Terminal"],
        ["YZK-009-YZA", "D", "", "", "X", "D", "Splice Connector", "Connector"],
        ["YZK-010-BCD", "X", "D", "D", "", "X", "Heat Shrink Tube", "Protection"],
        ["YZK-011-EFG", "D", "D", "X", "D", "D", "Power Distribution", "Distribution"],
        ["YZK-012-HIJ", "", "X", "D", "", "D", "Signal Wire 0.5mm", "Wire"],
        ["YZK-013-KLM", "D", "", "D", "D", "X", "Diagnostic Connector", "Connector"],
        ["YZK-014-NOP", "X", "D", "", "X", "D", "Rubber Grommet", "Protection"],
        ["YZK-015-QRS", "D", "X", "D", "D", "", "Junction Box", "Box"]
    ]

    data_store.master_bom_data = sample_data
    data_store.project_columns = ["Project_Alpha", "Project_Beta", "Project_Gamma", "Project_Delta", "Project_Echo"]

    data_store.log_activity(user["id"], "sample_master_bom", "Loaded sample Master BOM")

    return {
        "message": "Sample Master BOM loaded successfully",
        "rows": len(sample_data) - 1,
        "columns": len(sample_data[0]),
        "projects": data_store.project_columns,
        "categories": ["Harness", "Connector", "Terminal", "Wire", "Protection", "Relay", "Fuse", "Distribution", "Box"]
    }

@app.delete("/api/v1/master-bom")
async def clear_master_bom(user: dict = Depends(require_permission("delete"))):
    """Clear master BOM data"""
    data_store.master_bom_data = []
    data_store.project_columns = []

    data_store.log_activity(user["id"], "master_bom_clear", "Cleared Master BOM")

    return {"message": "Master BOM cleared successfully"}

@app.get("/api/v1/master-bom/projects")
async def get_project_columns(user: dict = Depends(get_current_user)):
    """Get available project columns"""
    return {
        "projects": data_store.project_columns,
        "count": len(data_store.project_columns)
    }

# Enhanced VLOOKUP processing endpoints
@app.post("/api/v1/vlookup/process")
async def process_vlookup(
    new_bom_job_id: str = Form(...),
    project_column: str = Form(...),
    part_number_column: Optional[int] = Form(0),
    user: dict = Depends(require_permission("write"))
):
    """Enhanced VLOOKUP processing with comprehensive analysis"""
    try:
        # Get new BOM data
        new_bom_job = data_store.processing_jobs.get(new_bom_job_id)
        if not new_bom_job:
            raise HTTPException(status_code=404, detail="New BOM job not found")

        new_bom_data = new_bom_job["data"]

        if not data_store.master_bom_data:
            raise HTTPException(status_code=400, detail="Master BOM not loaded")

        # Validate inputs
        if not new_bom_data or len(new_bom_data) < 2:
            raise HTTPException(status_code=400, detail="New BOM has no data")

        if part_number_column >= len(new_bom_data[0]):
            raise HTTPException(status_code=400, detail="Invalid part number column")

        # Find project column index in master BOM
        master_headers = data_store.master_bom_data[0]
        try:
            project_col_index = master_headers.index(project_column)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Project column '{project_column}' not found in Master BOM")

        # Create comprehensive lookup dictionary from master BOM
        master_lookup = {}
        duplicate_parts = {}

        for i, row in enumerate(data_store.master_bom_data[1:], 1):
            if len(row) > project_col_index:
                part_number = clean_part_number(str(row[0]) if row[0] else "")
                if part_number:
                    status = str(row[project_col_index]).strip() if row[project_col_index] else ""

                    # Track duplicates
                    if part_number in master_lookup:
                        if part_number not in duplicate_parts:
                            duplicate_parts[part_number] = [master_lookup[part_number]]
                        duplicate_parts[part_number].append(status)

                    master_lookup[part_number] = status

        # Process VLOOKUP with enhanced logic
        results = []
        status_counts = {"D": 0, "X": 0, "Empty": 0, "Not Found": 0, "Duplicate": 0}
        processing_details = []

        # Add header
        results.append(new_bom_data[0] + ["VLOOKUP Status", "Master BOM Status", "Notes"])

        for i, row in enumerate(new_bom_data[1:], 1):
            # Clean part number from new BOM
            original_part = str(row[part_number_column]) if len(row) > part_number_column and row[part_number_column] else ""
            cleaned_part = clean_part_number(original_part)

            vlookup_status = ""
            master_status = ""
            notes = ""

            if not cleaned_part:
                vlookup_status = "Empty"
                notes = "Empty part number"
                status_counts["Empty"] += 1
            elif cleaned_part in duplicate_parts:
                vlookup_status = "Duplicate"
                master_status = f"Multiple: {', '.join(duplicate_parts[cleaned_part])}"
                notes = f"Found {len(duplicate_parts[cleaned_part])} matches in Master BOM"
                status_counts["Duplicate"] += 1
            elif cleaned_part in master_lookup:
                master_status = master_lookup[cleaned_part]
                if master_status == "D":
                    vlookup_status = "D"
                    notes = "Active component"
                    status_counts["D"] += 1
                elif master_status == "X":
                    vlookup_status = "X"
                    notes = "Legacy component"
                    status_counts["X"] += 1
                else:
                    vlookup_status = "Empty"
                    notes = "Found but no status"
                    status_counts["Empty"] += 1
            else:
                vlookup_status = "Not Found"
                notes = "New component"
                status_counts["Not Found"] += 1

            # Add processing details
            processing_details.append({
                "row": i,
                "original_part": original_part,
                "cleaned_part": cleaned_part,
                "vlookup_status": vlookup_status,
                "master_status": master_status,
                "notes": notes
            })

            results.append(row + [vlookup_status, master_status, notes])

        # Create comprehensive result job
        result_job_id = str(uuid.uuid4())
        result_data = {
            "id": result_job_id,
            "type": "vlookup_results",
            "status": "completed",
            "project": project_column,
            "new_bom_job_id": new_bom_job_id,
            "part_number_column": part_number_column,
            "results": results,
            "status_counts": status_counts,
            "processing_details": processing_details,
            "master_bom_components": len(data_store.master_bom_data) - 1,
            "new_bom_components": len(new_bom_data) - 1,
            "processed_components": len(results) - 1,
            "duplicate_parts": duplicate_parts,
            "created_at": datetime.now().isoformat(),
            "created_by": user["id"],
            "processing_time": time.time()
        }
        data_store.processing_jobs[result_job_id] = result_data
        data_store.vlookup_results[result_job_id] = result_data

        data_store.log_activity(user["id"], "vlookup_process", f"Processed VLOOKUP for {project_column}")

        return {
            "job_id": result_job_id,
            "status": "completed",
            "project": project_column,
            "total_components": len(results) - 1,
            "status_counts": status_counts,
            "duplicate_parts_count": len(duplicate_parts),
            "preview": results[:6],  # First 5 rows + header
            "summary": {
                "master_bom_components": len(data_store.master_bom_data) - 1,
                "new_bom_components": len(new_bom_data) - 1,
                "processed_components": len(results) - 1,
                "match_rate": round((status_counts["D"] + status_counts["X"]) / max(len(results) - 1, 1) * 100, 2)
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"VLOOKUP processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"VLOOKUP processing error: {str(e)}")

@app.get("/api/v1/vlookup/results/{job_id}")
async def get_vlookup_results(job_id: str, user: dict = Depends(get_current_user)):
    """Get VLOOKUP results by job ID"""
    result = data_store.vlookup_results.get(job_id)
    if not result:
        raise HTTPException(status_code=404, detail="VLOOKUP results not found")

    return result

@app.get("/api/v1/vlookup/results")
async def list_vlookup_results(user: dict = Depends(get_current_user)):
    """List all VLOOKUP results"""
    results = []
    for job_id, result in data_store.vlookup_results.items():
        results.append({
            "job_id": job_id,
            "project": result["project"],
            "status": result["status"],
            "total_components": result["processed_components"],
            "status_counts": result["status_counts"],
            "created_at": result["created_at"],
            "created_by": result.get("created_by", "unknown")
        })

    return {"results": results, "total": len(results)}

@app.post("/api/v1/vlookup/preview")
async def preview_vlookup(
    new_bom_job_id: str = Form(...),
    project_column: str = Form(...),
    part_number_column: Optional[int] = Form(0),
    preview_rows: Optional[int] = Form(10),
    user: dict = Depends(get_current_user)
):
    """Preview VLOOKUP results without full processing"""
    try:
        # Get new BOM data
        new_bom_job = data_store.processing_jobs.get(new_bom_job_id)
        if not new_bom_job:
            raise HTTPException(status_code=404, detail="New BOM job not found")

        new_bom_data = new_bom_job["data"]

        if not data_store.master_bom_data:
            raise HTTPException(status_code=400, detail="Master BOM not loaded")

        # Find project column index
        master_headers = data_store.master_bom_data[0]
        try:
            project_col_index = master_headers.index(project_column)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Project column '{project_column}' not found")

        # Create lookup dictionary
        master_lookup = {}
        for row in data_store.master_bom_data[1:]:
            if len(row) > project_col_index:
                part_number = clean_part_number(str(row[0]) if row[0] else "")
                if part_number:
                    master_lookup[part_number] = str(row[project_col_index]).strip() if row[project_col_index] else ""

        # Preview processing
        preview_results = []
        preview_counts = {"D": 0, "X": 0, "Empty": 0, "Not Found": 0}

        # Add header
        preview_results.append(new_bom_data[0] + ["VLOOKUP Status"])

        # Process preview rows
        for i, row in enumerate(new_bom_data[1:preview_rows + 1], 1):
            if i > preview_rows:
                break

            original_part = str(row[part_number_column]) if len(row) > part_number_column and row[part_number_column] else ""
            cleaned_part = clean_part_number(original_part)

            if cleaned_part in master_lookup:
                status = master_lookup[cleaned_part]
                if status == "D":
                    vlookup_status = "D"
                    preview_counts["D"] += 1
                elif status == "X":
                    vlookup_status = "X"
                    preview_counts["X"] += 1
                else:
                    vlookup_status = "Empty"
                    preview_counts["Empty"] += 1
            else:
                vlookup_status = "Not Found"
                preview_counts["Not Found"] += 1

            preview_results.append(row + [vlookup_status])

        return {
            "preview": preview_results,
            "preview_counts": preview_counts,
            "total_new_bom_rows": len(new_bom_data) - 1,
            "preview_rows": len(preview_results) - 1,
            "project": project_column,
            "master_bom_components": len(data_store.master_bom_data) - 1
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"VLOOKUP preview error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"VLOOKUP preview error: {str(e)}")

# Export endpoints
@app.get("/api/v1/export/vlookup/{job_id}")
async def export_vlookup_results(
    job_id: str,
    format: str = "xlsx",
    user: dict = Depends(get_current_user)
):
    """Export VLOOKUP results to Excel or CSV"""
    try:
        result = data_store.vlookup_results.get(job_id)
        if not result:
            raise HTTPException(status_code=404, detail="VLOOKUP results not found")

        results_data = result["results"]

        # Create DataFrame
        df = pd.DataFrame(results_data[1:], columns=results_data[0])

        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"vlookup_results_{result['project']}_{timestamp}"

        if format.lower() == "csv":
            # Export as CSV
            output = io.StringIO()
            df.to_csv(output, index=False)
            content = output.getvalue()

            return StreamingResponse(
                io.BytesIO(content.encode()),
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename={filename}.csv"}
            )
        else:
            # Export as Excel with multiple sheets
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Main results
                df.to_excel(writer, sheet_name='VLOOKUP Results', index=False)

                # Summary sheet
                summary_data = {
                    "Metric": ["Total Components", "D Status", "X Status", "Empty Status", "Not Found", "Match Rate %"],
                    "Value": [
                        result["processed_components"],
                        result["status_counts"]["D"],
                        result["status_counts"]["X"],
                        result["status_counts"]["Empty"],
                        result["status_counts"]["Not Found"],
                        round((result["status_counts"]["D"] + result["status_counts"]["X"]) / max(result["processed_components"], 1) * 100, 2)
                    ]
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)

            output.seek(0)

            return StreamingResponse(
                output,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"}
            )

        data_store.log_activity(user["id"], "export_vlookup", f"Exported VLOOKUP results for {result['project']}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Export error: {str(e)}")

# Enhanced system endpoints
@app.get("/api/v1/system/status")
async def get_system_status(user: dict = Depends(get_current_user)):
    """Get comprehensive system status"""
    return {
        "status": "operational",
        "version": "2.0.0",
        "uptime": time.time(),
        "master_bom": {
            "loaded": len(data_store.master_bom_data) > 0,
            "rows": len(data_store.master_bom_data) - 1 if data_store.master_bom_data else 0,
            "projects": len(data_store.project_columns)
        },
        "jobs": {
            "total": len(data_store.processing_jobs),
            "vlookup_results": len(data_store.vlookup_results)
        },
        "users": {
            "total": len(data_store.users),
            "active_sessions": len(data_store.active_sessions)
        },
        "activity_logs": len(data_store.system_logs)
    }

# Admin endpoints
@app.get("/api/v1/admin/users")
async def list_users(user: dict = Depends(require_permission("admin"))):
    """List all users (admin only)"""
    users_list = []
    for email, user_data in data_store.users.items():
        users_list.append({
            "id": user_data["id"],
            "name": user_data["name"],
            "email": user_data["email"],
            "role": user_data["role"],
            "status": user_data["status"],
            "created_at": user_data["created_at"],
            "last_login": user_data["last_login"],
            "permissions": user_data["permissions"]
        })

    return {"users": users_list, "total": len(users_list)}

@app.post("/api/v1/admin/users")
async def create_user(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    user: dict = Depends(require_permission("admin"))
):
    """Create new user (admin only)"""
    if email in data_store.users:
        raise HTTPException(status_code=400, detail="User already exists")

    if role not in ["admin", "operator"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    permissions = ["read", "write", "delete", "admin"] if role == "admin" else ["read", "write"]

    new_user = {
        "id": f"user-{int(time.time())}",
        "name": name,
        "email": email,
        "role": role,
        "status": "active",
        "password": data_store._hash_password(password),
        "created_at": datetime.now().isoformat(),
        "last_login": None,
        "permissions": permissions
    }

    data_store.users[email] = new_user
    data_store.log_activity(user["id"], "user_create", f"Created user {email}")

    return {"message": "User created successfully", "user_id": new_user["id"]}

@app.put("/api/v1/admin/users/{user_email}")
async def update_user(
    user_email: str,
    name: Optional[str] = Form(None),
    role: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    user: dict = Depends(require_permission("admin"))
):
    """Update user (admin only)"""
    if user_email not in data_store.users:
        raise HTTPException(status_code=404, detail="User not found")

    target_user = data_store.users[user_email]

    if name:
        target_user["name"] = name
    if role and role in ["admin", "operator"]:
        target_user["role"] = role
        target_user["permissions"] = ["read", "write", "delete", "admin"] if role == "admin" else ["read", "write"]
    if status and status in ["active", "inactive"]:
        target_user["status"] = status

    data_store.log_activity(user["id"], "user_update", f"Updated user {user_email}")

    return {"message": "User updated successfully"}

@app.delete("/api/v1/admin/users/{user_email}")
async def delete_user(
    user_email: str,
    user: dict = Depends(require_permission("admin"))
):
    """Delete user (admin only)"""
    if user_email not in data_store.users:
        raise HTTPException(status_code=404, detail="User not found")

    if user_email == user["email"]:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    del data_store.users[user_email]
    data_store.log_activity(user["id"], "user_delete", f"Deleted user {user_email}")

    return {"message": "User deleted successfully"}

@app.get("/api/v1/admin/logs")
async def get_activity_logs(
    limit: Optional[int] = 100,
    user: dict = Depends(require_permission("admin"))
):
    """Get activity logs (admin only)"""
    logs = sorted(data_store.system_logs, key=lambda x: x["timestamp"], reverse=True)
    return {"logs": logs[:limit], "total": len(data_store.system_logs)}

@app.post("/api/v1/admin/reset-password")
async def reset_user_password(
    user_email: str = Form(...),
    new_password: str = Form(...),
    user: dict = Depends(require_permission("admin"))
):
    """Reset user password (admin only)"""
    if user_email not in data_store.users:
        raise HTTPException(status_code=404, detail="User not found")

    target_user = data_store.users[user_email]
    target_user["password"] = data_store._hash_password(new_password)

    data_store.log_activity(user["id"], "password_reset", f"Reset password for {user_email}")

    return {"message": "Password reset successfully"}

# Health and monitoring endpoints
@app.get("/api/v1/health/detailed")
async def detailed_health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "FlowForge ETL System",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "api": "healthy",
            "data_store": "healthy",
            "file_system": "healthy" if os.path.exists("uploads") else "warning"
        },
        "metrics": {
            "total_users": len(data_store.users),
            "active_sessions": len(data_store.active_sessions),
            "total_jobs": len(data_store.processing_jobs),
            "vlookup_results": len(data_store.vlookup_results),
            "activity_logs": len(data_store.system_logs),
            "master_bom_loaded": len(data_store.master_bom_data) > 0
        }
    }

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=404,
        content={"detail": "Endpoint not found", "path": str(request.url)}
    )

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    logger.error(f"Internal server error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    logger.info("FlowForge ETL System starting up...")
    logger.info(f"Version: 2.0.0")
    logger.info(f"Users configured: {len(data_store.users)}")
    logger.info("System ready!")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("FlowForge ETL System shutting down...")
    # Clear active sessions
    data_store.active_sessions.clear()
    logger.info("Shutdown complete!")

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting FlowForge ETL System...")
    print("📊 Features: Master BOM Management, VLOOKUP Processing, Data Export")
    print("🔐 Security: Authentication, Authorization, Activity Logging")
    print("🌐 Access: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
