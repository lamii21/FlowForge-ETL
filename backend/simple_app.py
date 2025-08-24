#!/usr/bin/env python3
"""
FlowForge ETL - Simple Demo Application
A minimal version to demonstrate the system without external dependencies
"""

import json
import os
import sqlite3
import hashlib
import uuid
import shutil
import mimetypes
from datetime import datetime
from typing import Dict, List, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import webbrowser
import tempfile
import sys

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import ETL components
try:
    import pandas as pd
    from app.services.etl_processor import (
        FlowForgeETLProcessor, ProcessingConfig, create_etl_processor, quick_process_file
    )
    ETL_AVAILABLE = True
    print("✅ ETL system loaded successfully")
except ImportError as e:
    print(f"⚠️  ETL system not available: {e}")
    ETL_AVAILABLE = False

class FlowForgeETLDemo:
    """Simple demo implementation of FlowForge ETL"""
    
    def __init__(self):
        self.db_path = "flowforge_demo.db"
        self.storage_path = "storage/documents"
        self.etl_output_path = "storage/etl_processed"
        self.init_database()
        self.init_storage()
        self.init_etl()
        self.users = {}
        self.master_boms = {}
        self.processing_jobs = {}
        self.document_libraries = {}
        self.documents = {}

        # Create default admin user and sample data
        self.create_default_user()
        self.create_sample_libraries()
        self.create_sample_documents()
    
    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create users table with proper schema migration
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                department TEXT,
                role TEXT DEFAULT 'user',
                is_active BOOLEAN DEFAULT 1,
                is_approved BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                approved_at TIMESTAMP,
                approved_by INTEGER,
                last_login TIMESTAMP,
                FOREIGN KEY (approved_by) REFERENCES users (id)
            )
        ''')

        # Check if old users table exists and migrate data
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if cursor.fetchone():
            # Get existing columns
            cursor.execute("PRAGMA table_info(users)")
            existing_columns = [column[1] for column in cursor.fetchall()]

            # Migrate data if old table exists
            if 'department' not in existing_columns:
                # Copy data from old table to new table
                cursor.execute('''
                    INSERT INTO users_new (id, email, password_hash, full_name, role, created_at)
                    SELECT id, email, password_hash, full_name, role, created_at FROM users
                ''')

                # Drop old table and rename new table
                cursor.execute('DROP TABLE users')
                cursor.execute('ALTER TABLE users_new RENAME TO users')
            else:
                # Table already has new schema, drop the new table
                cursor.execute('DROP TABLE users_new')
        else:
            # No old table exists, rename new table
            cursor.execute('ALTER TABLE users_new RENAME TO users')

        # Create user_requests table for registration requests
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                full_name TEXT NOT NULL,
                department TEXT,
                requested_role TEXT DEFAULT 'user',
                business_justification TEXT,
                manager_email TEXT,
                status TEXT DEFAULT 'pending',
                request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_date TIMESTAMP,
                reviewed_by INTEGER,
                review_notes TEXT,
                FOREIGN KEY (reviewed_by) REFERENCES users (id)
            )
        ''')

        # Create user_sessions table for session management
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                ip_address TEXT,
                user_agent TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Create master_boms table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS master_boms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                total_parts INTEGER DEFAULT 0,
                projects TEXT,
                uploaded_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (uploaded_by) REFERENCES users (id)
            )
        ''')
        
        # Create processing_jobs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processing_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                progress REAL DEFAULT 0.0,
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Create document_libraries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS document_libraries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                library_type TEXT NOT NULL,
                enable_versioning BOOLEAN DEFAULT 1,
                enable_approval BOOLEAN DEFAULT 0,
                enable_checkout BOOLEAN DEFAULT 1,
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (created_by) REFERENCES users (id)
            )
        ''')

        # Create documents table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                library_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                title TEXT,
                description TEXT,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                content_type TEXT,
                status TEXT DEFAULT 'published',
                version_major INTEGER DEFAULT 1,
                version_minor INTEGER DEFAULT 0,
                is_current_version BOOLEAN DEFAULT 1,
                is_checked_out BOOLEAN DEFAULT 0,
                checked_out_by INTEGER,
                checked_out_at TIMESTAMP,
                tags TEXT,
                created_by INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                modified_by INTEGER,
                modified_at TIMESTAMP,
                FOREIGN KEY (library_id) REFERENCES document_libraries (id),
                FOREIGN KEY (created_by) REFERENCES users (id),
                FOREIGN KEY (modified_by) REFERENCES users (id),
                FOREIGN KEY (checked_out_by) REFERENCES users (id)
            )
        ''')

        # Create document_comments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS document_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (document_id) REFERENCES documents (id),
                FOREIGN KEY (created_by) REFERENCES users (id)
            )
        ''')

        # Create document_activities table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS document_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                library_id INTEGER NOT NULL,
                activity_type TEXT NOT NULL,
                description TEXT,
                user_id INTEGER NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (document_id) REFERENCES documents (id),
                FOREIGN KEY (library_id) REFERENCES document_libraries (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        conn.commit()
        conn.close()

    def init_storage(self):
        """Initialize file storage directories"""
        os.makedirs(self.storage_path, exist_ok=True)
        os.makedirs(self.etl_output_path, exist_ok=True)
        for i in range(1, 7):  # Create directories for 6 libraries
            os.makedirs(os.path.join(self.storage_path, str(i)), exist_ok=True)
        print(f"Storage initialized: {self.storage_path}")
        print(f"ETL output directory: {self.etl_output_path}")

    def init_etl(self):
        """Initialize ETL processor"""
        if ETL_AVAILABLE:
            try:
                self.etl_processor = create_etl_processor(self.etl_output_path)
                print("✅ ETL processor initialized")
            except Exception as e:
                print(f"⚠️  ETL processor initialization failed: {e}")
                self.etl_processor = None
        else:
            self.etl_processor = None

    def create_default_user(self):
        """Create default admin user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if admin user exists
        cursor.execute("SELECT id FROM users WHERE email = ?", ("admin@flowforge.com",))
        if not cursor.fetchone():
            password_hash = hashlib.sha256("admin123".encode()).hexdigest()
            cursor.execute('''
                INSERT INTO users (email, password_hash, full_name, department, role, is_active, is_approved, approved_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', ("admin@flowforge.com", password_hash, "System Administrator", "IT", "admin", 1, 1))
            conn.commit()
        
        conn.close()

    def create_sample_libraries(self):
        """Create sample document libraries"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        libraries = [
            (1, "Master BOM Files", "Component specifications and bill of materials", "master_bom"),
            (2, "Processing Files", "Data processing inputs and outputs", "processing_files"),
            (3, "Reports & Analytics", "Quality reports and operational analytics", "reports"),
            (4, "Shared Documents", "Team collaboration and meeting notes", "shared_documents"),
            (5, "Templates", "Standardized document templates", "templates"),
            (6, "Quality Documents", "Compliance and quality assurance files", "quality_docs")
        ]

        for lib_id, name, description, lib_type in libraries:
            cursor.execute('''
                INSERT OR REPLACE INTO document_libraries
                (id, name, description, library_type, created_by)
                VALUES (?, ?, ?, ?, ?)
            ''', (lib_id, name, description, lib_type, 1))

        conn.commit()
        conn.close()

    def create_sample_documents(self):
        """Create sample documents"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Sample documents for different libraries
        documents = [
            # Master BOM Files
            (1, 1, "Automotive_Harness_Master_2024.xlsx", "Automotive Harness Master 2024",
             "Master BOM containing 1,247 component specifications", "1/harness_master.xlsx",
             2457600, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "published", 2, 1, "automotive,harness,bom,components,q1-2024", 1),

            (2, 1, "Wire_Assembly_Components.xlsx", "Wire Assembly Components",
             "Wire assembly component specifications", "1/wire_assembly.xlsx",
             1887436, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "checkout", 1, 8, "wire,assembly,components", 2),

            (3, 1, "Connector_Specifications_Q1.xlsx", "Connector Specifications Q1",
             "Q1 connector specifications and requirements", "1/connector_specs.xlsx",
             913408, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "draft", 1, 3, "connector,specifications,q1", 3),

            (4, 1, "Engine_Components_Specification.pdf", "Engine Components Specification",
             "Engine component technical specifications", "1/engine_components.pdf",
             3355443, "application/pdf", "published", 1, 0, "engine,components,specifications", 4),

            # Processing Files
            (5, 2, "Component_Data_Batch_01.csv", "Component Data Batch 01",
             "Batch processing data for component enrichment", "2/batch_01.csv",
             1258291, "text/csv", "published", 1, 0, "processing,batch,data", 1),

            (6, 2, "Enriched_Parts_List.xlsx", "Enriched Parts List",
             "Processed and enriched component data", "2/enriched_parts.xlsx",
             3251200, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "published", 1, 5, "enriched,parts,processed", 1),

            # Reports
            (7, 3, "Quality_Analysis_Q1_2024.pdf", "Quality Analysis Q1 2024",
             "Comprehensive quality analysis report", "3/quality_analysis.pdf",
             2936832, "application/pdf", "published", 1, 0, "quality,analysis,report", 5),

            (8, 3, "Processing_Statistics.xlsx", "Processing Statistics",
             "System processing performance statistics", "3/processing_stats.xlsx",
             1572864, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "published", 2, 3, "statistics,performance,processing", 1)
        ]

        for doc_data in documents:
            cursor.execute('''
                INSERT OR REPLACE INTO documents
                (id, library_id, name, title, description, file_path, file_size, content_type,
                 status, version_major, version_minor, tags, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', doc_data)

        # Set checkout status for wire assembly document
        cursor.execute('''
            UPDATE documents SET is_checked_out = 1, checked_out_by = 2,
            checked_out_at = CURRENT_TIMESTAMP WHERE id = 2
        ''')

        conn.commit()
        conn.close()

        # Create sample files
        self.create_sample_files()

    def create_sample_files(self):
        """Create sample files in storage"""
        sample_files = {
            "1/harness_master.xlsx": self.create_sample_excel_content(),
            "1/wire_assembly.xlsx": self.create_sample_excel_content(),
            "1/connector_specs.xlsx": self.create_sample_excel_content(),
            "1/engine_components.pdf": b"Sample PDF content for engine components",
            "2/batch_01.csv": self.create_sample_csv_content(),
            "2/enriched_parts.xlsx": self.create_sample_excel_content(),
            "3/quality_analysis.pdf": b"Sample PDF content for quality analysis",
            "3/processing_stats.xlsx": self.create_sample_excel_content()
        }

        for file_path, content in sample_files.items():
            full_path = os.path.join(self.storage_path, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            if isinstance(content, str):
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
            else:
                with open(full_path, 'wb') as f:
                    f.write(content)

    def create_sample_excel_content(self):
        """Create sample Excel-like content as CSV"""
        return '''Part Number,Description,Supplier,Project,Quantity,Unit Price,Lead Time,Status
C-4471,Automotive Connector Type A,Yazaki Supplier 1,Project Alpha,1000,2.45,14,Active
C-4472,Wire Harness Assembly,Yazaki Supplier 2,Project Beta,500,15.30,21,Active
C-4473,Terminal Block Standard,Yazaki Supplier 1,Project Alpha,2000,0.85,7,Active
C-4474,Insulation Sleeve 12mm,Yazaki Supplier 3,Project Gamma,1500,0.25,10,Active
C-4475,Connector Housing Large,Yazaki Supplier 2,Project Beta,800,3.75,18,Active
C-4476,Wire Terminal Gold Plated,Yazaki Supplier 1,Project Alpha,3000,0.15,5,Active
C-4477,Heat Shrink Tubing 6mm,Yazaki Supplier 3,Project Gamma,2500,0.08,7,Active
C-4478,Automotive Relay 12V,Yazaki Supplier 4,Project Delta,200,8.90,28,Active
C-4479,Fuse Holder Inline,Yazaki Supplier 2,Project Beta,600,1.25,14,Active
C-4480,Cable Tie Heavy Duty,Yazaki Supplier 5,Project Epsilon,5000,0.05,3,Active'''

    def create_sample_csv_content(self):
        """Create sample CSV content"""
        return '''Part Number,Quantity,Location,Last Updated
C-4471,1000,Warehouse A,2024-01-15
C-4472,500,Warehouse B,2024-01-14
C-4473,2000,Warehouse A,2024-01-13
C-4474,1500,Warehouse C,2024-01-12
C-4475,800,Warehouse B,2024-01-11'''

    def authenticate_user(self, email: str, password: str) -> Optional[Dict]:
        """Authenticate user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cursor.execute('''
            SELECT id, email, full_name, role, is_active, is_approved FROM users
            WHERE email = ? AND password_hash = ?
        ''', (email, password_hash))

        user = cursor.fetchone()

        if user:
            user_id, email, full_name, role, is_active, is_approved = user

            # Check if user is approved and active
            if not is_approved:
                conn.close()
                return {"error": "Account pending approval", "status": "pending"}

            if not is_active:
                conn.close()
                return {"error": "Account deactivated", "status": "deactivated"}

            # Update last login
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user_id,))
            conn.commit()

            conn.close()
            return {
                "id": user_id,
                "email": email,
                "full_name": full_name,
                "role": role,
                "status": "active"
            }

        conn.close()
        return None
    
    def get_dashboard_stats(self) -> Dict:
        """Get dashboard statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get total BOMs
        cursor.execute("SELECT COUNT(*) FROM master_boms")
        total_boms = cursor.fetchone()[0]
        
        # Get total jobs
        cursor.execute("SELECT COUNT(*) FROM processing_jobs")
        total_jobs = cursor.fetchone()[0]
        
        # Get completed jobs
        cursor.execute("SELECT COUNT(*) FROM processing_jobs WHERE status = 'completed'")
        completed_jobs = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "total_boms": total_boms,
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "success_rate": (completed_jobs / total_jobs * 100) if total_jobs > 0 else 0
        }

    def get_libraries(self):
        """Get all document libraries"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, name, description, library_type, created_at,
                   (SELECT COUNT(*) FROM documents WHERE library_id = document_libraries.id) as doc_count
            FROM document_libraries ORDER BY name
        ''')

        libraries = []
        for row in cursor.fetchall():
            libraries.append({
                "id": row[0],
                "name": row[1],
                "description": row[2],
                "library_type": row[3],
                "created_at": row[4],
                "document_count": row[5]
            })

        conn.close()
        return libraries

    def get_library_documents(self, library_id: int):
        """Get documents from a specific library"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT d.id, d.name, d.title, d.description, d.file_size, d.content_type,
                   d.status, d.version_major, d.version_minor, d.is_checked_out,
                   d.checked_out_by, d.checked_out_at, d.tags, d.created_at, d.modified_at,
                   u1.full_name as creator_name, u2.full_name as modifier_name,
                   u3.full_name as checked_out_user_name
            FROM documents d
            LEFT JOIN users u1 ON d.created_by = u1.id
            LEFT JOIN users u2 ON d.modified_by = u2.id
            LEFT JOIN users u3 ON d.checked_out_by = u3.id
            WHERE d.library_id = ? AND d.is_current_version = 1
            ORDER BY d.modified_at DESC, d.created_at DESC
        ''', (library_id,))

        documents = []
        for row in cursor.fetchall():
            documents.append({
                "id": row[0],
                "name": row[1],
                "title": row[2],
                "description": row[3],
                "file_size": row[4],
                "content_type": row[5],
                "status": row[6],
                "version_major": row[7],
                "version_minor": row[8],
                "is_checked_out": bool(row[9]),
                "checked_out_by": row[10],
                "checked_out_at": row[11],
                "tags": row[12],
                "created_at": row[13],
                "modified_at": row[14],
                "creator_name": row[15],
                "modifier_name": row[16],
                "checked_out_user_name": row[17]
            })

        conn.close()
        return documents

    def get_document(self, doc_id: int):
        """Get a specific document"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT d.*, l.name as library_name, u1.full_name as creator_name,
                   u2.full_name as modifier_name, u3.full_name as checked_out_user_name
            FROM documents d
            LEFT JOIN document_libraries l ON d.library_id = l.id
            LEFT JOIN users u1 ON d.created_by = u1.id
            LEFT JOIN users u2 ON d.modified_by = u2.id
            LEFT JOIN users u3 ON d.checked_out_by = u3.id
            WHERE d.id = ?
        ''', (doc_id,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return {
            "id": row[0],
            "library_id": row[1],
            "name": row[2],
            "title": row[3],
            "description": row[4],
            "file_path": row[5],
            "file_size": row[6],
            "content_type": row[7],
            "status": row[8],
            "version_major": row[9],
            "version_minor": row[10],
            "version_label": row[11],
            "is_current_version": bool(row[12]),
            "is_checked_out": bool(row[13]),
            "checked_out_by": row[14],
            "checked_out_at": row[15],
            "tags": row[16],
            "created_by": row[17],
            "created_at": row[18],
            "modified_by": row[19],
            "modified_at": row[20],
            "library_name": row[21],
            "creator_name": row[22],
            "modifier_name": row[23],
            "checked_out_user_name": row[24]
        }

    def checkout_document(self, doc_id: int, user_id: int = 1):
        """Check out a document"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if already checked out
        cursor.execute('SELECT is_checked_out, checked_out_by FROM documents WHERE id = ?', (doc_id,))
        result = cursor.fetchone()

        if result and result[0]:  # Already checked out
            if result[1] == user_id:
                conn.close()
                return {"success": True, "message": "Already checked out by you"}
            else:
                conn.close()
                return {"success": False, "message": "Document is checked out by another user"}

        # Check out the document
        cursor.execute('''
            UPDATE documents
            SET is_checked_out = 1, checked_out_by = ?, checked_out_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (user_id, doc_id))

        conn.commit()
        conn.close()

        return {"success": True, "message": "Document checked out successfully"}

    def checkin_document(self, doc_id: int, user_id: int = 1, comment: str = ""):
        """Check in a document"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Verify user has it checked out
        cursor.execute('SELECT checked_out_by FROM documents WHERE id = ? AND is_checked_out = 1', (doc_id,))
        result = cursor.fetchone()

        if not result or result[0] != user_id:
            conn.close()
            return {"success": False, "message": "Document is not checked out by you"}

        # Check in the document
        cursor.execute('''
            UPDATE documents
            SET is_checked_out = 0, checked_out_by = NULL, checked_out_at = NULL,
                modified_by = ?, modified_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (user_id, doc_id))

        # Log activity
        cursor.execute('''
            INSERT INTO document_activities (document_id, library_id, activity_type, description, user_id)
            SELECT ?, library_id, 'checked_in', ?, ? FROM documents WHERE id = ?
        ''', (doc_id, f"Document checked in: {comment}", user_id, doc_id))

        conn.commit()
        conn.close()

        return {"success": True, "message": "Document checked in successfully"}

    def get_document_comments(self, doc_id: int):
        """Get comments for a document"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT c.id, c.content, c.created_at, u.full_name, u.email
            FROM document_comments c
            LEFT JOIN users u ON c.created_by = u.id
            WHERE c.document_id = ?
            ORDER BY c.created_at DESC
        ''', (doc_id,))

        comments = []
        for row in cursor.fetchall():
            comments.append({
                "id": row[0],
                "content": row[1],
                "created_at": row[2],
                "author_name": row[3],
                "author_email": row[4]
            })

        conn.close()
        return comments

    def add_document_comment(self, doc_id: int, content: str, user_id: int = 1):
        """Add a comment to a document"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO document_comments (document_id, content, created_by)
            VALUES (?, ?, ?)
        ''', (doc_id, content, user_id))

        conn.commit()
        conn.close()

        return {"success": True, "message": "Comment added successfully"}

    def submit_user_request(self, email: str, full_name: str, department: str,
                           requested_role: str = "user", business_justification: str = "",
                           manager_email: str = ""):
        """Submit a new user access request"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if email already exists in users or pending requests
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            conn.close()
            return {"success": False, "message": "User with this email already exists"}

        cursor.execute("SELECT id FROM user_requests WHERE email = ? AND status = 'pending'", (email,))
        if cursor.fetchone():
            conn.close()
            return {"success": False, "message": "A pending request already exists for this email"}

        # Insert new request
        cursor.execute('''
            INSERT INTO user_requests (email, full_name, department, requested_role,
                                     business_justification, manager_email)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (email, full_name, department, requested_role, business_justification, manager_email))

        conn.commit()
        conn.close()

        return {"success": True, "message": "Access request submitted successfully. You will be notified when reviewed."}

    def get_pending_requests(self):
        """Get all pending user requests"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, full_name, department, requested_role,
                   business_justification, manager_email, request_date
            FROM user_requests
            WHERE status = 'pending'
            ORDER BY request_date ASC
        ''')

        requests = []
        for row in cursor.fetchall():
            requests.append({
                "id": row[0],
                "email": row[1],
                "full_name": row[2],
                "department": row[3],
                "requested_role": row[4],
                "business_justification": row[5],
                "manager_email": row[6],
                "request_date": row[7]
            })

        conn.close()
        return requests

    def approve_user_request(self, request_id: int, admin_user_id: int = 1, notes: str = ""):
        """Approve a user request and create the user account"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get request details
        cursor.execute('''
            SELECT email, full_name, department, requested_role, business_justification
            FROM user_requests WHERE id = ? AND status = 'pending'
        ''', (request_id,))

        request_data = cursor.fetchone()
        if not request_data:
            conn.close()
            return {"success": False, "message": "Request not found or already processed"}

        email, full_name, department, role, justification = request_data

        # Generate temporary password
        import secrets
        temp_password = secrets.token_urlsafe(12)
        password_hash = hashlib.sha256(temp_password.encode()).hexdigest()

        try:
            # Create user account
            cursor.execute('''
                INSERT INTO users (email, password_hash, full_name, department, role,
                                 is_active, is_approved, approved_at, approved_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
            ''', (email, password_hash, full_name, department, role, 1, 1, admin_user_id))

            # Update request status
            cursor.execute('''
                UPDATE user_requests
                SET status = 'approved', reviewed_date = CURRENT_TIMESTAMP,
                    reviewed_by = ?, review_notes = ?
                WHERE id = ?
            ''', (admin_user_id, notes, request_id))

            conn.commit()
            conn.close()

            return {
                "success": True,
                "message": "User approved and account created",
                "temp_password": temp_password,
                "email": email
            }

        except Exception as e:
            conn.rollback()
            conn.close()
            return {"success": False, "message": f"Error creating user: {str(e)}"}

    def reject_user_request(self, request_id: int, admin_user_id: int = 1, notes: str = ""):
        """Reject a user request"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE user_requests
            SET status = 'rejected', reviewed_date = CURRENT_TIMESTAMP,
                reviewed_by = ?, review_notes = ?
            WHERE id = ? AND status = 'pending'
        ''', (admin_user_id, notes, request_id))

        if cursor.rowcount == 0:
            conn.close()
            return {"success": False, "message": "Request not found or already processed"}

        conn.commit()
        conn.close()

        return {"success": True, "message": "User request rejected"}

    def get_all_users(self):
        """Get all users for admin management"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT u.id, u.email, u.full_name, u.department, u.role, u.is_active,
                   u.is_approved, u.created_at, u.last_login, approver.full_name as approved_by_name
            FROM users u
            LEFT JOIN users approver ON u.approved_by = approver.id
            ORDER BY u.created_at DESC
        ''')

        users = []
        for row in cursor.fetchall():
            users.append({
                "id": row[0],
                "email": row[1],
                "full_name": row[2],
                "department": row[3],
                "role": row[4],
                "is_active": bool(row[5]),
                "is_approved": bool(row[6]),
                "created_at": row[7],
                "last_login": row[8],
                "approved_by_name": row[9]
            })

        conn.close()
        return users

    def update_user_status(self, user_id: int, is_active: bool, admin_user_id: int = 1):
        """Activate or deactivate a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE users SET is_active = ? WHERE id = ? AND id != ?
        ''', (is_active, user_id, admin_user_id))  # Prevent admin from deactivating themselves

        if cursor.rowcount == 0:
            conn.close()
            return {"success": False, "message": "User not found or cannot modify admin"}

        conn.commit()
        conn.close()

        status = "activated" if is_active else "deactivated"
        return {"success": True, "message": f"User {status} successfully"}

    def reset_user_password(self, user_id: int):
        """Reset user password and return new temporary password"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Generate new temporary password
        import secrets
        temp_password = secrets.token_urlsafe(12)
        password_hash = hashlib.sha256(temp_password.encode()).hexdigest()

        cursor.execute('''
            UPDATE users SET password_hash = ? WHERE id = ?
        ''', (password_hash, user_id))

        if cursor.rowcount == 0:
            conn.close()
            return {"success": False, "message": "User not found"}

        # Get user email
        cursor.execute("SELECT email FROM users WHERE id = ?", (user_id,))
        email = cursor.fetchone()[0]

        conn.commit()
        conn.close()

        return {
            "success": True,
            "message": "Password reset successfully",
            "temp_password": temp_password,
            "email": email
        }

    def get_bom_analytics(self):
        """Get comprehensive BOM analytics data"""
        # Sample BOM data for analytics
        analytics_data = {
            "component_categories": {
                "labels": ["Connectors", "Wire Harnesses", "Terminals", "Housings", "Relays", "Fuses", "Sensors"],
                "data": [1247, 856, 2134, 678, 234, 189, 156],
                "colors": ["#C41E3A", "#1B365D", "#28a745", "#ffc107", "#17a2b8", "#6f42c1", "#fd7e14"]
            },
            "supplier_distribution": {
                "labels": ["Yazaki Supplier 1", "Yazaki Supplier 2", "Yazaki Supplier 3", "Yazaki Supplier 4", "Yazaki Supplier 5", "Others"],
                "data": [35, 28, 18, 12, 5, 2],
                "colors": ["#C41E3A", "#1B365D", "#28a745", "#ffc107", "#17a2b8", "#6c757d"]
            },
            "cost_analysis": {
                "monthly_costs": {
                    "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                    "datasets": [
                        {
                            "label": "Material Costs",
                            "data": [245000, 267000, 289000, 312000, 298000, 334000],
                            "borderColor": "#C41E3A",
                            "backgroundColor": "rgba(196, 30, 58, 0.1)"
                        },
                        {
                            "label": "Labor Costs",
                            "data": [89000, 92000, 95000, 98000, 94000, 101000],
                            "borderColor": "#1B365D",
                            "backgroundColor": "rgba(27, 54, 93, 0.1)"
                        }
                    ]
                },
                "cost_breakdown": {
                    "labels": ["Materials", "Labor", "Overhead", "Quality", "Logistics"],
                    "data": [65, 18, 10, 4, 3],
                    "colors": ["#C41E3A", "#1B365D", "#28a745", "#ffc107", "#17a2b8"]
                }
            },
            "quality_metrics": {
                "defect_rates": {
                    "labels": ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"],
                    "datasets": [
                        {
                            "label": "Defect Rate (%)",
                            "data": [2.3, 1.8, 1.5, 1.2],
                            "borderColor": "#dc3545",
                            "backgroundColor": "rgba(220, 53, 69, 0.1)"
                        },
                        {
                            "label": "Target Rate (%)",
                            "data": [2.0, 2.0, 2.0, 2.0],
                            "borderColor": "#28a745",
                            "backgroundColor": "rgba(40, 167, 69, 0.1)",
                            "borderDash": [5, 5]
                        }
                    ]
                },
                "supplier_quality": {
                    "labels": ["Yazaki Supplier 1", "Yazaki Supplier 2", "Yazaki Supplier 3", "Yazaki Supplier 4", "Yazaki Supplier 5"],
                    "data": [98.5, 97.2, 99.1, 96.8, 98.9],
                    "colors": ["#28a745", "#28a745", "#28a745", "#ffc107", "#28a745"]
                }
            },
            "inventory_analysis": {
                "stock_levels": {
                    "labels": ["Critical", "Low", "Normal", "High", "Excess"],
                    "data": [45, 123, 3456, 892, 67],
                    "colors": ["#dc3545", "#fd7e14", "#28a745", "#17a2b8", "#6c757d"]
                },
                "turnover_rates": {
                    "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                    "data": [4.2, 4.5, 4.8, 4.3, 4.7, 5.1],
                    "borderColor": "#1B365D",
                    "backgroundColor": "rgba(27, 54, 93, 0.1)"
                }
            },
            "project_analysis": {
                "project_distribution": {
                    "labels": ["Project Alpha", "Project Beta", "Project Gamma", "Project Delta", "Project Epsilon"],
                    "data": [2847, 1923, 1456, 987, 567],
                    "colors": ["#C41E3A", "#1B365D", "#28a745", "#ffc107", "#17a2b8"]
                },
                "timeline_progress": {
                    "labels": ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6"],
                    "datasets": [
                        {
                            "label": "Planned Components",
                            "data": [500, 1200, 1800, 2400, 3000, 3500],
                            "borderColor": "#1B365D",
                            "backgroundColor": "rgba(27, 54, 93, 0.1)"
                        },
                        {
                            "label": "Actual Components",
                            "data": [520, 1150, 1920, 2380, 3100, 3450],
                            "borderColor": "#C41E3A",
                            "backgroundColor": "rgba(196, 30, 58, 0.1)"
                        }
                    ]
                }
            },
            "summary_metrics": {
                "total_components": 5494,
                "active_suppliers": 23,
                "total_projects": 8,
                "avg_cost_per_component": 12.45,
                "quality_score": 98.2,
                "inventory_turnover": 4.6,
                "cost_variance": -2.3,
                "delivery_performance": 96.8
            }
        }

        return analytics_data

    def format_file_size(self, size_bytes):
        """Format file size in human readable format"""
        if size_bytes is None:
            return "Unknown"

        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def format_datetime(self, dt_string):
        """Format datetime string"""
        if not dt_string:
            return "Unknown"

        try:
            from datetime import datetime
            dt = datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
            return dt.strftime("%b %d, %Y %H:%M")
        except:
            return dt_string

    def get_file_type_name(self, content_type):
        """Get human readable file type name"""
        type_map = {
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel',
            'application/vnd.ms-excel': 'Excel',
            'text/csv': 'CSV',
            'application/pdf': 'PDF',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'Word',
            'application/msword': 'Word'
        }
        return type_map.get(content_type, 'Document')

class FlowForgeHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler for FlowForge demo"""
    
    def __init__(self, *args, **kwargs):
        self.demo = FlowForgeETLDemo()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == "/" or path == "/index.html":
            self.serve_homepage()
        elif path == "/api/health":
            self.serve_health_check()
        elif path == "/api/dashboard":
            self.serve_dashboard()
        elif path == "/dashboard":
            self.serve_dashboard_page()
        elif path == "/master-bom":
            self.serve_master_bom_page()
        elif path == "/processing":
            self.serve_processing_page()
        elif path == "/reports":
            self.serve_reports_page()
        elif path == "/sharepoint":
            self.serve_sharepoint_page()
        elif path.startswith("/document/view/"):
            self.serve_document_view(path)
        elif path.startswith("/document/edit/"):
            self.serve_document_edit(path)
        elif path.startswith("/document/export/"):
            self.serve_document_export(path)
        elif path == "/admin":
            self.serve_admin_panel()
        elif path == "/request-access":
            self.serve_request_access_page()
        elif path == "/bom-analytics":
            self.serve_bom_analytics_page()
        elif path.startswith("/api/"):
            self.handle_api_request(path)
        elif path.startswith("/static/"):
            self.serve_static_file(path)
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == "/api/auth/login":
            self.handle_login()
        elif path == "/api/auth/request":
            self.handle_user_request()
        elif path.startswith("/api/"):
            self.handle_api_request(path)
        else:
            self.send_error(404, "Not Found")
    
    def serve_homepage(self):
        """Serve the beautiful Yazaki Group homepage"""
        try:
            # Try to serve the new beautiful homepage
            with open('yazaki_homepage.html', 'r', encoding='utf-8') as f:
                html_content = f.read()
        except FileNotFoundError:
            # Fallback to inline HTML if file not found
            html_content = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FlowForge ETL - Yazaki Group Manufacturing Intelligence Platform</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-dark-red: #A01729;
            --yazaki-blue: #1B365D;
            --yazaki-light-blue: #2E5984;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --yazaki-gold: #FFD700;
            --yazaki-silver: #C0C0C0;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.24);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07), 0 1px 3px rgba(0,0,0,0.06);
            --shadow-lg: 0 10px 15px rgba(0,0,0,0.1), 0 4px 6px rgba(0,0,0,0.05);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--yazaki-gray);
            color: var(--yazaki-text);
            line-height: 1.6;
        }

        .header {
            background: linear-gradient(135deg, var(--yazaki-blue) 0%, var(--yazaki-light-blue) 100%);
            color: white;
            padding: 0;
            box-shadow: var(--shadow-lg);
            position: relative;
            overflow: hidden;
        }

        .header::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs><pattern id="grid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M 10 0 L 0 0 0 10" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="0.5"/></pattern></defs><rect width="100" height="100" fill="url(%23grid)"/></svg>');
        }

        .header-content {
            position: relative;
            z-index: 1;
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .logo-section {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .logo {
            width: 48px;
            height: 48px;
            background: var(--yazaki-red);
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 1.5rem;
            color: white;
        }

        .header-title {
            font-size: 1.75rem;
            font-weight: 600;
            margin: 0;
        }

        .header-subtitle {
            font-size: 0.95rem;
            opacity: 0.9;
            font-weight: 300;
            margin-top: 0.25rem;
        }

        .header-actions {
            display: flex;
            gap: 1rem;
            align-items: center;
        }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background: rgba(255,255,255,0.1);
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-size: 0.875rem;
        }

        .status-dot {
            width: 8px;
            height: 8px;
            background: #10B981;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .user-info {
            display: flex;
            align-items: center;
            gap: 1rem;
            font-size: 0.875rem;
        }

        .main-nav {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            box-shadow: var(--shadow-sm);
        }

        .nav-container {
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            padding: 0 2rem;
        }

        .nav-item {
            padding: 1rem 1.5rem;
            color: var(--yazaki-dark-gray);
            text-decoration: none;
            font-weight: 500;
            border-bottom: 3px solid transparent;
            transition: all 0.3s ease;
        }

        .nav-item:hover, .nav-item.active {
            color: var(--yazaki-red);
            border-bottom-color: var(--yazaki-red);
        }

        .dashboard-header {
            margin-bottom: 2rem;
            text-align: center;
        }

        .dashboard-header h2 {
            font-size: 2rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .dashboard-header p {
            color: var(--yazaki-dark-gray);
            font-size: 1.1rem;
        }

        .quick-actions {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .action-card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            text-align: center;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .action-card:hover {
            transform: translateY(-4px);
            box-shadow: var(--shadow-md);
            border-color: var(--yazaki-red);
        }

        .action-icon {
            font-size: 1.5rem;
            font-weight: 700;
            color: white;
            background: var(--yazaki-red);
            width: 60px;
            height: 60px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            letter-spacing: 1px;
        }

        .action-card h3 {
            color: var(--yazaki-blue);
            font-weight: 600;
            margin-bottom: 0.5rem;
        }

        .action-card p {
            color: var(--yazaki-dark-gray);
            font-size: 0.875rem;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }

        .main-grid {
            display: grid;
            grid-template-columns: 1fr 400px;
            gap: 2rem;
            margin-bottom: 2rem;
        }

        .content-section {
            display: flex;
            flex-direction: column;
            gap: 2rem;
        }

        .sidebar {
            display: flex;
            flex-direction: column;
            gap: 2rem;
        }

        .card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            transition: all 0.3s ease;
        }

        .card:hover {
            box-shadow: var(--shadow-md);
            transform: translateY(-1px);
        }

        .card-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.5rem;
            padding-bottom: 1rem;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .card-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
            margin: 0;
        }

        .card-subtitle {
            color: var(--yazaki-dark-gray);
            font-size: 0.875rem;
            margin-top: 0.25rem;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1.5rem;
        }

        .stat-card {
            background: white;
            padding: 2rem;
            border-radius: 12px;
            text-align: center;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            position: relative;
            overflow: hidden;
        }

        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, var(--yazaki-red), var(--yazaki-blue));
        }

        .stat-number {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .stat-label {
            color: var(--yazaki-dark-gray);
            font-size: 0.875rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .btn {
            background: linear-gradient(135deg, var(--yazaki-red) 0%, var(--yazaki-dark-red) 100%);
            color: white;
            border: none;
            padding: 0.875rem 2rem;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 500;
            transition: all 0.3s ease;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            box-shadow: var(--shadow-sm);
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }

        .btn:active {
            transform: translateY(0);
        }

        .btn-secondary {
            background: linear-gradient(135deg, var(--yazaki-blue) 0%, var(--yazaki-light-blue) 100%);
        }

        .feature-list {
            list-style: none;
            display: grid;
            gap: 1rem;
        }

        .feature-item {
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            padding: 1rem;
            background: var(--yazaki-gray);
            border-radius: 8px;
            border-left: 4px solid var(--yazaki-red);
        }

        .feature-icon {
            width: 24px;
            height: 24px;
            background: var(--yazaki-red);
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 0.75rem;
            font-weight: 600;
            flex-shrink: 0;
        }

        .feature-content h4 {
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 0.25rem;
        }

        .feature-content p {
            color: var(--yazaki-dark-gray);
            font-size: 0.875rem;
        }

        .login-card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-md);
            border: 1px solid var(--yazaki-border);
        }

        .form-group {
            margin: 1.5rem 0;
        }

        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .form-group input {
            width: 100%;
            padding: 1rem;
            border: 2px solid var(--yazaki-border);
            border-radius: 8px;
            font-size: 1rem;
            transition: all 0.3s ease;
            background: white;
        }

        .form-group input:focus {
            outline: none;
            border-color: var(--yazaki-red);
            box-shadow: 0 0 0 3px rgba(196, 30, 58, 0.1);
        }

        .alert {
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
            border-left: 4px solid var(--yazaki-blue);
        }

        .alert-info {
            background: rgba(27, 54, 93, 0.05);
            color: var(--yazaki-blue);
        }

        .tech-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 1rem;
        }

        .tech-item {
            background: var(--yazaki-gray);
            padding: 1rem;
            border-radius: 8px;
            text-align: center;
            border: 1px solid var(--yazaki-border);
        }

        .tech-item strong {
            color: var(--yazaki-red);
            display: block;
            margin-bottom: 0.5rem;
        }

        .activity-list {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .activity-item {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 1rem;
            background: var(--yazaki-gray);
            border-radius: 8px;
            border-left: 4px solid var(--yazaki-blue);
        }

        .activity-time {
            font-weight: 600;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            min-width: 60px;
        }

        .activity-content {
            flex: 1;
        }

        .activity-title {
            font-weight: 600;
            color: var(--yazaki-text);
            margin-bottom: 0.25rem;
        }

        .activity-desc {
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
        }

        .activity-status {
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
        }

        .activity-status.success {
            background: rgba(16, 185, 129, 0.1);
            color: #10B981;
        }

        .activity-status.processing {
            background: rgba(59, 130, 246, 0.1);
            color: #3B82F6;
        }

        .activity-status.pending {
            background: rgba(245, 158, 11, 0.1);
            color: #F59E0B;
        }

        .production-metrics {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .metric-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 0;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .metric-row:last-child {
            border-bottom: none;
        }

        .metric-label {
            font-weight: 500;
            color: var(--yazaki-dark-gray);
        }

        .metric-value {
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .metric-value.status-active {
            color: #10B981;
        }

        .alerts-list {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .alert-item {
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            padding: 1rem;
            border-radius: 8px;
        }

        .alert-item.info {
            background: rgba(59, 130, 246, 0.05);
            border-left: 4px solid #3B82F6;
        }

        .alert-item.warning {
            background: rgba(245, 158, 11, 0.05);
            border-left: 4px solid #F59E0B;
        }

        .alert-item.success {
            background: rgba(16, 185, 129, 0.05);
            border-left: 4px solid #10B981;
        }

        .alert-icon {
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
        }

        .alert-content {
            flex: 1;
        }

        .alert-title {
            font-weight: 600;
            color: var(--yazaki-text);
            margin-bottom: 0.25rem;
        }

        .alert-desc {
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
        }

        .quick-links {
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }

        .quick-link {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 1rem;
            color: var(--yazaki-text);
            text-decoration: none;
            border-radius: 8px;
            transition: all 0.3s ease;
        }

        .quick-link:hover {
            background: var(--yazaki-gray);
            color: var(--yazaki-red);
        }

        .quick-link-icon {
            width: 32px;
            height: 32px;
            background: var(--yazaki-red);
            color: white;
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.5px;
        }

        @media (max-width: 1024px) {
            .main-grid {
                grid-template-columns: 1fr;
            }

            .stats-grid {
                grid-template-columns: repeat(2, 1fr);
            }

            .header-content {
                flex-direction: column;
                text-align: center;
                gap: 1rem;
            }
        }

        @media (max-width: 768px) {
            .container {
                padding: 1rem;
            }

            .stats-grid {
                grid-template-columns: 1fr;
            }

            .card {
                padding: 1.5rem;
            }

            .header-content {
                padding: 1.5rem;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-content">
            <div class="logo-section">
                <div class="logo">Y</div>
                <div>
                    <h1 class="header-title">Component Data Management System</h1>
                    <p class="header-subtitle">Yazaki Group Manufacturing Operations</p>
                </div>
            </div>
            <div class="header-actions">
                <div class="user-info">
                    <span>Welcome, Production Manager</span>
                    <div class="status-indicator">
                        <div class="status-dot"></div>
                        <span>Online</span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <nav class="main-nav">
        <div class="nav-container">
            <a href="/" class="nav-item active">Dashboard</a>
            <a href="/master-bom" class="nav-item">Master BOM</a>
            <a href="/processing" class="nav-item">Data Processing</a>
            <a href="/reports" class="nav-item">Reports</a>
            <a href="/sharepoint" class="nav-item">Document Library</a>
            <a href="#" class="nav-item">Quality Control</a>
            <a href="#" class="nav-item">Settings</a>
        </div>
    </nav>

    <div class="container">
        <div class="dashboard-header">
            <h2>Production Dashboard</h2>
            <p>Real-time component data management and processing status</p>
        </div>

        <div class="quick-actions">
            <div class="action-card" onclick="window.location.href='/master-bom'">
                <div class="action-icon">BOM</div>
                <h3>Upload Master BOM</h3>
                <p>Import new component specifications</p>
            </div>
            <div class="action-card" onclick="window.location.href='/bom-analytics'">
                <div class="action-icon">CHART</div>
                <h3>BOM Analytics</h3>
                <p>Comprehensive component analysis</p>
            </div>
            <div class="action-card" onclick="window.location.href='/processing'">
                <div class="action-icon">PROC</div>
                <h3>Process Data Files</h3>
                <p>Enrich component data automatically</p>
            </div>
            <div class="action-card" onclick="window.location.href='/sharepoint'">
                <div class="action-icon">DOC</div>
                <h3>Document Library</h3>
                <p>Manage and share documents</p>
            </div>
            <div class="action-card" onclick="window.location.href='/admin'">
                <div class="action-icon">ADMIN</div>
                <h3>User Management</h3>
                <p>Manage users and access requests</p>
            </div>
        </div>

        <div class="main-grid">
            <div class="content-section">

                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Today's Operations</h3>
                            <p class="card-subtitle">Current production metrics</p>
                        </div>
                    </div>
                    <div class="stats-grid" id="stats-grid">
                        <div class="stat-card">
                            <div class="stat-number" id="total-boms">12</div>
                            <div class="stat-label">Active BOMs</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number" id="total-jobs">847</div>
                            <div class="stat-label">Components Processed</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number" id="completed-jobs">823</div>
                            <div class="stat-label">Successfully Matched</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number" id="success-rate">97.2%</div>
                            <div class="stat-label">Quality Rate</div>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Recent Activity</h3>
                            <p class="card-subtitle">Latest processing operations</p>
                        </div>
                    </div>
                    <div class="activity-list">
                        <div class="activity-item">
                            <div class="activity-time">14:32</div>
                            <div class="activity-content">
                                <div class="activity-title">BOM Update Completed</div>
                                <div class="activity-desc">Automotive_Harness_Q1_2024.xlsx - 1,247 components processed</div>
                            </div>
                            <div class="activity-status success">Complete</div>
                        </div>
                        <div class="activity-item">
                            <div class="activity-time">14:15</div>
                            <div class="activity-content">
                                <div class="activity-title">Data Enrichment Started</div>
                                <div class="activity-desc">Wire_Assembly_Parts.csv - Processing 892 components</div>
                            </div>
                            <div class="activity-status processing">In Progress</div>
                        </div>
                        <div class="activity-item">
                            <div class="activity-time">13:58</div>
                            <div class="activity-content">
                                <div class="activity-title">Quality Check Passed</div>
                                <div class="activity-desc">Connector_Specifications.xlsx - All validations successful</div>
                            </div>
                            <div class="activity-status success">Verified</div>
                        </div>
                        <div class="activity-item">
                            <div class="activity-time">13:45</div>
                            <div class="activity-content">
                                <div class="activity-title">New BOM Uploaded</div>
                                <div class="activity-desc">Engine_Components_Master.xlsx - Ready for processing</div>
                            </div>
                            <div class="activity-status pending">Queued</div>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Platform Capabilities</h3>
                            <p class="card-subtitle">Comprehensive manufacturing data processing features</p>
                        </div>
                    </div>
                    <div class="feature-list">
                        <div class="feature-item">
                            <div class="feature-icon">BOM</div>
                            <div class="feature-content">
                                <h4>Master BOM Management</h4>
                                <p>Advanced Excel upload support with automated validation and version control</p>
                            </div>
                        </div>
                        <div class="feature-item">
                            <div class="feature-icon">ETL</div>
                            <div class="feature-content">
                                <h4>VLOOKUP-Style Enrichment</h4>
                                <p>High-performance component matching with configurable enrichment rules</p>
                            </div>
                        </div>
                        <div class="feature-item">
                            <div class="feature-icon">SEC</div>
                            <div class="feature-content">
                                <h4>Role-Based Access Control</h4>
                                <p>Enterprise security with Admin, Operator, and Viewer permission levels</p>
                            </div>
                        </div>
                        <div class="feature-item">
                            <div class="feature-icon">MON</div>
                            <div class="feature-content">
                                <h4>Real-Time Processing</h4>
                                <p>Live progress tracking with comprehensive audit trails for compliance</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="sidebar">
                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Production Status</h3>
                            <p class="card-subtitle">Current shift overview</p>
                        </div>
                    </div>
                    <div class="production-metrics">
                        <div class="metric-row">
                            <span class="metric-label">Shift:</span>
                            <span class="metric-value">Day Shift (06:00-14:00)</span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-label">Line Status:</span>
                            <span class="metric-value status-active">All Lines Active</span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-label">Quality Score:</span>
                            <span class="metric-value">97.2%</span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-label">Efficiency:</span>
                            <span class="metric-value">94.8%</span>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Alerts & Notifications</h3>
                            <p class="card-subtitle">System status updates</p>
                        </div>
                    </div>
                    <div class="alerts-list">
                        <div class="alert-item info">
                            <div class="alert-icon">ℹ</div>
                            <div class="alert-content">
                                <div class="alert-title">Scheduled Maintenance</div>
                                <div class="alert-desc">System backup at 18:00 today</div>
                            </div>
                        </div>
                        <div class="alert-item warning">
                            <div class="alert-icon">⚠</div>
                            <div class="alert-content">
                                <div class="alert-title">Low Stock Alert</div>
                                <div class="alert-desc">Connector type C-4471 below threshold</div>
                            </div>
                        </div>
                        <div class="alert-item success">
                            <div class="alert-icon">✓</div>
                            <div class="alert-content">
                                <div class="alert-title">Quality Milestone</div>
                                <div class="alert-desc">Zero defects for 72 hours</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <div>
                            <h3 class="card-title">Quick Access</h3>
                            <p class="card-subtitle">Frequently used functions</p>
                        </div>
                    </div>
                    <div class="quick-links">
                        <a href="/master-bom" class="quick-link">
                            <span class="quick-link-icon">BOM</span>
                            <span>Master BOM Management</span>
                        </a>
                        <a href="/bom-analytics" class="quick-link">
                            <span class="quick-link-icon">CHART</span>
                            <span>BOM Analytics</span>
                        </a>
                        <a href="/processing" class="quick-link">
                            <span class="quick-link-icon">PROC</span>
                            <span>Data Processing</span>
                        </a>
                        <a href="/reports" class="quick-link">
                            <span class="quick-link-icon">RPT</span>
                            <span>Quality Reports</span>
                        </a>
                        <a href="/sharepoint" class="quick-link">
                            <span class="quick-link-icon">DOC</span>
                            <span>Document Library</span>
                        </a>
                        <a href="/admin" class="quick-link">
                            <span class="quick-link-icon">ADMIN</span>
                            <span>User Management</span>
                        </a>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Load dashboard stats
        fetch('/api/dashboard')
            .then(response => response.json())
            .then(data => {
                document.getElementById('total-boms').textContent = data.total_boms;
                document.getElementById('total-jobs').textContent = data.total_jobs;
                document.getElementById('completed-jobs').textContent = data.completed_jobs;
                document.getElementById('success-rate').textContent = data.success_rate.toFixed(1) + '%';
            })
            .catch(error => console.error('Error loading stats:', error));
        
        // Handle login form
        document.getElementById('login-form').addEventListener('submit', function(e) {
            e.preventDefault();
            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;
            
            fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Login successful! In a full implementation, you would be redirected to the dashboard.');
                } else {
                    alert('Login failed: ' + data.message);
                }
            })
            .catch(error => {
                console.error('Login error:', error);
                alert('Login error occurred');
            });
        });
    </script>
</body>
</html>
        '''
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html_content.encode())
    
    def serve_health_check(self):
        """Serve health check endpoint"""
        health_data = {
            "status": "healthy",
            "service": "FlowForge ETL Demo",
            "version": "1.0.0",
            "timestamp": datetime.now().isoformat()
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(health_data).encode())
    
    def serve_dashboard(self):
        """Serve dashboard statistics"""
        stats = self.demo.get_dashboard_stats()

        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(stats).encode())

    def handle_api_request(self, path):
        """Handle API requests"""
        try:
            if path == "/api/libraries":
                if self.command == "GET":
                    libraries = self.demo.get_libraries()
                    self.send_json_response(libraries)
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path.startswith("/api/libraries/") and "/documents" in path:
                # Extract library ID from path like /api/libraries/1/documents
                parts = path.split('/')
                if len(parts) >= 4:
                    library_id = int(parts[3])
                    if self.command == "GET":
                        documents = self.demo.get_library_documents(library_id)
                        self.send_json_response(documents)
                    else:
                        self.send_error(405, "Method Not Allowed")
                else:
                    self.send_error(400, "Invalid library ID")

            elif path.startswith("/api/documents/"):
                # Extract document ID from path
                parts = path.split('/')
                if len(parts) >= 4:
                    doc_id = int(parts[3])

                    if path.endswith("/checkout"):
                        if self.command == "POST":
                            result = self.demo.checkout_document(doc_id)
                            self.send_json_response(result)
                        else:
                            self.send_error(405, "Method Not Allowed")

                    elif path.endswith("/checkin"):
                        if self.command == "POST":
                            # Get comment from request body
                            content_length = int(self.headers.get('Content-Length', 0))
                            if content_length > 0:
                                post_data = self.rfile.read(content_length)
                                data = json.loads(post_data.decode())
                                comment = data.get('comment', '')
                            else:
                                comment = ''

                            result = self.demo.checkin_document(doc_id, comment=comment)
                            self.send_json_response(result)
                        else:
                            self.send_error(405, "Method Not Allowed")

                    elif path.endswith("/comments"):
                        if self.command == "GET":
                            comments = self.demo.get_document_comments(doc_id)
                            self.send_json_response(comments)
                        elif self.command == "POST":
                            content_length = int(self.headers.get('Content-Length', 0))
                            if content_length > 0:
                                post_data = self.rfile.read(content_length)
                                data = json.loads(post_data.decode())
                                content = data.get('content', '')
                                result = self.demo.add_document_comment(doc_id, content)
                                self.send_json_response(result)
                            else:
                                self.send_error(400, "Missing comment content")
                        else:
                            self.send_error(405, "Method Not Allowed")

                    else:
                        # Get document details
                        if self.command == "GET":
                            document = self.demo.get_document(doc_id)
                            if document:
                                self.send_json_response(document)
                            else:
                                self.send_error(404, "Document not found")
                        else:
                            self.send_error(405, "Method Not Allowed")
                else:
                    self.send_error(400, "Invalid document ID")

            elif path == "/api/bom/analytics":
                if self.command == "GET":
                    analytics = self.demo.get_bom_analytics()
                    self.send_json_response(analytics)
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path == "/api/admin/users":
                if self.command == "GET":
                    users = self.demo.get_all_users()
                    self.send_json_response(users)
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path == "/api/admin/requests":
                if self.command == "GET":
                    requests = self.demo.get_pending_requests()
                    self.send_json_response(requests)
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path.startswith("/api/admin/requests/") and "/approve" in path:
                if self.command == "POST":
                    parts = path.split('/')
                    if len(parts) >= 5:
                        request_id = int(parts[4])
                        content_length = int(self.headers.get('Content-Length', 0))
                        notes = ""
                        if content_length > 0:
                            post_data = self.rfile.read(content_length)
                            data = json.loads(post_data.decode())
                            notes = data.get('notes', '')

                        result = self.demo.approve_user_request(request_id, notes=notes)
                        self.send_json_response(result)
                    else:
                        self.send_error(400, "Invalid request ID")
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path.startswith("/api/admin/requests/") and "/reject" in path:
                if self.command == "POST":
                    parts = path.split('/')
                    if len(parts) >= 5:
                        request_id = int(parts[4])
                        content_length = int(self.headers.get('Content-Length', 0))
                        notes = ""
                        if content_length > 0:
                            post_data = self.rfile.read(content_length)
                            data = json.loads(post_data.decode())
                            notes = data.get('notes', '')

                        result = self.demo.reject_user_request(request_id, notes=notes)
                        self.send_json_response(result)
                    else:
                        self.send_error(400, "Invalid request ID")
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path.startswith("/api/admin/users/") and "/status" in path:
                if self.command == "POST":
                    parts = path.split('/')
                    if len(parts) >= 5:
                        user_id = int(parts[4])
                        content_length = int(self.headers.get('Content-Length', 0))
                        if content_length > 0:
                            post_data = self.rfile.read(content_length)
                            data = json.loads(post_data.decode())
                            is_active = data.get('is_active', True)
                            result = self.demo.update_user_status(user_id, is_active)
                            self.send_json_response(result)
                        else:
                            self.send_error(400, "Missing status data")
                    else:
                        self.send_error(400, "Invalid user ID")
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path.startswith("/api/admin/users/") and "/reset-password" in path:
                if self.command == "POST":
                    parts = path.split('/')
                    if len(parts) >= 5:
                        user_id = int(parts[4])
                        result = self.demo.reset_user_password(user_id)
                        self.send_json_response(result)
                    else:
                        self.send_error(400, "Invalid user ID")
                else:
                    self.send_error(405, "Method Not Allowed")

            # ETL Endpoints
            elif path == "/api/etl/test":
                if self.command == "GET":
                    self.handle_etl_test()
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path == "/api/etl/quick-process":
                if self.command == "POST":
                    self.handle_etl_quick_process()
                else:
                    self.send_error(405, "Method Not Allowed")

            elif path == "/api/etl/status":
                if self.command == "GET":
                    self.handle_etl_status()
                else:
                    self.send_error(405, "Method Not Allowed")

            else:
                self.send_error(404, "API endpoint not found")

        except ValueError:
            self.send_error(400, "Invalid ID format")
        except Exception as e:
            self.send_error(500, f"Internal server error: {str(e)}")

    def send_json_response(self, data):
        """Send JSON response"""
        response = json.dumps(data, default=str)
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(response.encode())

    def handle_etl_test(self):
        """Handle ETL test endpoint"""
        if not ETL_AVAILABLE or not self.demo.etl_processor:
            self.send_json_response({
                "success": False,
                "error": "ETL system not available"
            })
            return

        try:
            # Create sample test data
            test_data = {
                'Part_Number': ['P001', 'P002', 'P003', 'P001'],
                'Description': ['Connector A', 'Wire B', 'Terminal C', 'Connector A'],
                'Quantity': [10, 20, 15, 10],
                'Price': [1.50, 0.75, 2.25, 1.50]
            }

            # Create temporary file
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
                df = pd.DataFrame(test_data)
                df.to_csv(f.name, index=False)
                temp_file = f.name

            try:
                # Process with ETL
                result = quick_process_file(temp_file, self.demo.etl_output_path)

                response = {
                    "success": True,
                    "message": "ETL test completed successfully",
                    "metrics": result.metrics.to_dict(),
                    "output_files": list(result.output_files.keys()),
                    "validation_errors": len(result.validation_errors)
                }

            finally:
                # Clean up temp file
                if os.path.exists(temp_file):
                    os.unlink(temp_file)

            self.send_json_response(response)

        except Exception as e:
            self.send_json_response({
                "success": False,
                "error": f"ETL test failed: {str(e)}"
            })

    def handle_etl_quick_process(self):
        """Handle ETL quick process endpoint"""
        if not ETL_AVAILABLE or not self.demo.etl_processor:
            self.send_json_response({
                "success": False,
                "error": "ETL system not available"
            })
            return

        try:
            # For demo purposes, create sample data
            # In real implementation, this would handle file uploads
            sample_data = {
                'Part_Number': ['P001', 'P002', 'P003', 'P004', 'P005'],
                'Description': ['Connector A', 'Wire B', 'Terminal C', 'Relay D', 'Fuse E'],
                'Quantity': [10, 20, 15, 5, 8],
                'Price': [1.50, 0.75, 2.25, 12.00, 3.50],
                'Supplier': ['Supplier 1', 'Supplier 2', 'Supplier 1', 'Supplier 3', 'Supplier 2']
            }

            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
                df = pd.DataFrame(sample_data)
                df.to_csv(f.name, index=False)
                temp_file = f.name

            try:
                result = quick_process_file(temp_file, self.demo.etl_output_path)

                response = {
                    "success": True,
                    "message": "File processed successfully",
                    "metrics": result.metrics.to_dict(),
                    "output_files": result.output_files,
                    "validation_summary": {
                        "errors": len([e for e in result.validation_errors if e.severity.value == "error"]),
                        "warnings": len([e for e in result.validation_errors if e.severity.value == "warning"])
                    }
                }

            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)

            self.send_json_response(response)

        except Exception as e:
            self.send_json_response({
                "success": False,
                "error": f"Processing failed: {str(e)}"
            })

    def handle_etl_status(self):
        """Handle ETL status endpoint"""
        try:
            # Check ETL system status
            status = {
                "etl_available": ETL_AVAILABLE,
                "processor_initialized": self.demo.etl_processor is not None,
                "output_directory": self.demo.etl_output_path,
                "supported_formats": ["CSV", "Excel", "JSON"] if ETL_AVAILABLE else [],
                "pandas_version": pd.__version__ if ETL_AVAILABLE else None
            }

            # Check output directory
            if os.path.exists(self.demo.etl_output_path):
                files = os.listdir(self.demo.etl_output_path)
                status["processed_files_count"] = len(files)
                status["recent_files"] = files[-5:] if files else []
            else:
                status["processed_files_count"] = 0
                status["recent_files"] = []

            self.send_json_response({
                "success": True,
                "status": status
            })

        except Exception as e:
            self.send_json_response({
                "success": False,
                "error": f"Status check failed: {str(e)}"
            })

    def serve_dashboard_page(self):
        """Serve the professional dashboard page"""
        dashboard_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FlowForge ETL - Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-dark-red: #A01729;
            --yazaki-blue: #1B365D;
            --yazaki-light-blue: #2E5984;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.24);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07), 0 1px 3px rgba(0,0,0,0.06);
            --shadow-lg: 0 10px 15px rgba(0,0,0,0.1), 0 4px 6px rgba(0,0,0,0.05);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', sans-serif;
            background: var(--yazaki-gray);
            color: var(--yazaki-text);
            line-height: 1.6;
        }

        .navbar {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }

        .navbar-brand {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .logo {
            width: 40px;
            height: 40px;
            background: var(--yazaki-red);
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            color: white;
        }

        .navbar-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .navbar-nav {
            display: flex;
            gap: 2rem;
            align-items: center;
        }

        .nav-link {
            color: var(--yazaki-dark-gray);
            text-decoration: none;
            font-weight: 500;
            padding: 0.5rem 1rem;
            border-radius: 6px;
            transition: all 0.3s ease;
        }

        .nav-link:hover, .nav-link.active {
            background: var(--yazaki-red);
            color: white;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }

        .dashboard-header {
            margin-bottom: 2rem;
        }

        .dashboard-title {
            font-size: 2rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .dashboard-subtitle {
            color: var(--yazaki-dark-gray);
            font-size: 1.1rem;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .metric-card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            position: relative;
            overflow: hidden;
        }

        .metric-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, var(--yazaki-red), var(--yazaki-blue));
        }

        .metric-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 1rem;
        }

        .metric-icon {
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--yazaki-red), var(--yazaki-dark-red));
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
        }

        .metric-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .metric-label {
            color: var(--yazaki-dark-gray);
            font-size: 0.875rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .metric-change {
            font-size: 0.875rem;
            font-weight: 500;
            margin-top: 0.5rem;
        }

        .metric-change.positive {
            color: #10B981;
        }

        .metric-change.negative {
            color: #EF4444;
        }

        .content-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 2rem;
        }

        .card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }

        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
            padding-bottom: 1rem;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .card-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .table {
            width: 100%;
            border-collapse: collapse;
        }

        .table th,
        .table td {
            padding: 1rem;
            text-align: left;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .table th {
            background: var(--yazaki-gray);
            font-weight: 600;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .status-badge {
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .status-completed {
            background: rgba(16, 185, 129, 0.1);
            color: #10B981;
        }

        .status-processing {
            background: rgba(59, 130, 246, 0.1);
            color: #3B82F6;
        }

        .status-pending {
            background: rgba(245, 158, 11, 0.1);
            color: #F59E0B;
        }

        .progress-bar {
            width: 100%;
            height: 8px;
            background: var(--yazaki-border);
            border-radius: 4px;
            overflow: hidden;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--yazaki-red), var(--yazaki-blue));
            transition: width 0.3s ease;
        }

        .activity-item {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 1rem 0;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .activity-item:last-child {
            border-bottom: none;
        }

        .activity-icon {
            width: 32px;
            height: 32px;
            background: var(--yazaki-gray);
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .activity-content {
            flex: 1;
        }

        .activity-title {
            font-weight: 500;
            color: var(--yazaki-text);
            margin-bottom: 0.25rem;
        }

        .activity-time {
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
        }

        @media (max-width: 1024px) {
            .content-grid {
                grid-template-columns: 1fr;
            }

            .metrics-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }

        @media (max-width: 768px) {
            .container {
                padding: 1rem;
            }

            .metrics-grid {
                grid-template-columns: 1fr;
            }

            .navbar {
                padding: 1rem;
            }

            .navbar-nav {
                gap: 1rem;
            }
        }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">FF</div>
            <div class="navbar-title">FlowForge ETL</div>
        </div>
        <div class="navbar-nav">
            <a href="/dashboard" class="nav-link active">Dashboard</a>
            <a href="/" class="nav-link">Overview</a>
            <a href="#" class="nav-link">Master BOM</a>
            <a href="#" class="nav-link">Processing</a>
            <a href="#" class="nav-link">Reports</a>
        </div>
    </nav>

    <div class="container">
        <div class="dashboard-header">
            <h1 class="dashboard-title">Operations Dashboard</h1>
            <p class="dashboard-subtitle">Real-time monitoring and system analytics</p>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-header">
                    <div>
                        <div class="metric-value" id="total-files">156</div>
                        <div class="metric-label">Total Files Processed</div>
                        <div class="metric-change positive">+12% from last month</div>
                    </div>
                    <div class="metric-icon">📊</div>
                </div>
            </div>

            <div class="metric-card">
                <div class="metric-header">
                    <div>
                        <div class="metric-value" id="active-jobs">3</div>
                        <div class="metric-label">Active Processing Jobs</div>
                        <div class="metric-change positive">2 completing soon</div>
                    </div>
                    <div class="metric-icon">⚡</div>
                </div>
            </div>

            <div class="metric-card">
                <div class="metric-header">
                    <div>
                        <div class="metric-value" id="success-rate">94.5%</div>
                        <div class="metric-label">Success Rate</div>
                        <div class="metric-change positive">+2.1% improvement</div>
                    </div>
                    <div class="metric-icon">✓</div>
                </div>
            </div>

            <div class="metric-card">
                <div class="metric-header">
                    <div>
                        <div class="metric-value" id="avg-time">2.3m</div>
                        <div class="metric-label">Average Processing Time</div>
                        <div class="metric-change negative">+15s from baseline</div>
                    </div>
                    <div class="metric-icon">⏱️</div>
                </div>
            </div>
        </div>

        <div class="content-grid">
            <div class="card">
                <div class="card-header">
                    <h3 class="card-title">Recent Processing Jobs</h3>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>File Name</th>
                            <th>Status</th>
                            <th>Progress</th>
                            <th>Started</th>
                            <th>Match Rate</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>components_batch_Q1_2024.xlsx</td>
                            <td><span class="status-badge status-completed">Completed</span></td>
                            <td>
                                <div class="progress-bar">
                                    <div class="progress-fill" style="width: 100%"></div>
                                </div>
                            </td>
                            <td>2 hours ago</td>
                            <td>95.2%</td>
                        </tr>
                        <tr>
                            <td>parts_inventory_update.csv</td>
                            <td><span class="status-badge status-processing">Processing</span></td>
                            <td>
                                <div class="progress-bar">
                                    <div class="progress-fill" style="width: 67%"></div>
                                </div>
                            </td>
                            <td>45 minutes ago</td>
                            <td>-</td>
                        </tr>
                        <tr>
                            <td>supplier_components_jan.xlsx</td>
                            <td><span class="status-badge status-pending">Pending</span></td>
                            <td>
                                <div class="progress-bar">
                                    <div class="progress-fill" style="width: 0%"></div>
                                </div>
                            </td>
                            <td>5 minutes ago</td>
                            <td>-</td>
                        </tr>
                    </tbody>
                </table>
            </div>

            <div class="card">
                <div class="card-header">
                    <h3 class="card-title">System Activity</h3>
                </div>
                <div class="activity-list">
                    <div class="activity-item">
                        <div class="activity-icon">UP</div>
                        <div class="activity-content">
                            <div class="activity-title">Master BOM uploaded</div>
                            <div class="activity-time">automotive_parts_v2.xlsx - 3 minutes ago</div>
                        </div>
                    </div>
                    <div class="activity-item">
                        <div class="activity-icon">OK</div>
                        <div class="activity-content">
                            <div class="activity-title">Processing completed</div>
                            <div class="activity-time">components_batch_Q1.xlsx - 2 hours ago</div>
                        </div>
                    </div>
                    <div class="activity-item">
                        <div class="activity-icon">ST</div>
                        <div class="activity-content">
                            <div class="activity-title">Job started</div>
                            <div class="activity-time">parts_inventory_update.csv - 45 minutes ago</div>
                        </div>
                    </div>
                    <div class="activity-item">
                        <div class="activity-icon">LG</div>
                        <div class="activity-content">
                            <div class="activity-title">User login</div>
                            <div class="activity-time">operator@yazaki.com - 1 hour ago</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(dashboard_html.encode())

    def serve_master_bom_page(self):
        """Serve the Master BOM management page"""
        master_bom_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Master BOM Management - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }

        .navbar {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }

        .navbar-brand {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .logo {
            width: 40px;
            height: 40px;
            background: var(--yazaki-red);
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            color: white;
        }

        .navbar-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .nav-links {
            display: flex;
            gap: 2rem;
        }

        .nav-link {
            color: var(--yazaki-dark-gray);
            text-decoration: none;
            font-weight: 500;
            padding: 0.5rem 1rem;
            border-radius: 6px;
            transition: all 0.3s ease;
        }

        .nav-link:hover, .nav-link.active {
            background: var(--yazaki-red);
            color: white;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }

        .page-header {
            margin-bottom: 2rem;
        }

        .page-title {
            font-size: 2rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .page-subtitle {
            color: var(--yazaki-dark-gray);
            font-size: 1.1rem;
        }

        .upload-section {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }

        .upload-area {
            border: 2px dashed var(--yazaki-border);
            border-radius: 12px;
            padding: 3rem;
            text-align: center;
            background: var(--yazaki-gray);
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .upload-area:hover {
            border-color: var(--yazaki-red);
            background: rgba(196, 30, 58, 0.05);
        }

        .upload-icon {
            font-size: 1rem;
            font-weight: 700;
            color: white;
            background: var(--yazaki-red);
            width: 60px;
            height: 60px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            letter-spacing: 1px;
        }

        .upload-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .upload-desc {
            color: var(--yazaki-dark-gray);
            margin-bottom: 1.5rem;
        }

        .btn {
            background: linear-gradient(135deg, var(--yazaki-red), #A01729);
            color: white;
            border: none;
            padding: 0.875rem 2rem;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 500;
            transition: all 0.3s ease;
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }

        .bom-list {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }

        .table {
            width: 100%;
            border-collapse: collapse;
        }

        .table th,
        .table td {
            padding: 1rem;
            text-align: left;
            border-bottom: 1px solid var(--yazaki-border);
        }

        .table th {
            background: var(--yazaki-gray);
            font-weight: 600;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            text-transform: uppercase;
        }

        .status-badge {
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
        }

        .status-active {
            background: rgba(16, 185, 129, 0.1);
            color: #10B981;
        }

        .status-pending {
            background: rgba(245, 158, 11, 0.1);
            color: #F59E0B;
        }

        .action-btn {
            background: none;
            border: 1px solid var(--yazaki-border);
            color: var(--yazaki-blue);
            padding: 0.5rem 1rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.875rem;
            transition: all 0.3s ease;
        }

        .action-btn:hover {
            background: var(--yazaki-blue);
            color: white;
        }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Component Data Management</div>
        </div>
        <div class="nav-links">
            <a href="/" class="nav-link">Dashboard</a>
            <a href="/master-bom" class="nav-link active">Master BOM</a>
            <a href="/processing" class="nav-link">Processing</a>
            <a href="/reports" class="nav-link">Reports</a>
        </div>
    </nav>

    <div class="container">
        <div class="page-header">
            <h1 class="page-title">Master BOM Management</h1>
            <p class="page-subtitle">Upload and manage component specifications and bill of materials</p>
        </div>

        <div class="upload-section">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1.5rem;">Upload New Master BOM</h3>
            <div class="upload-area" onclick="document.getElementById('file-input').click()">
                <div class="upload-icon">UPLOAD</div>
                <div class="upload-title">Drop Excel file here or click to browse</div>
                <div class="upload-desc">Supported formats: .xlsx, .xls (Maximum size: 50MB)</div>
                <button class="btn">Select File</button>
                <input type="file" id="file-input" accept=".xlsx,.xls" style="display: none;">
            </div>
        </div>

        <div class="bom-list">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1.5rem;">Current Master BOMs</h3>
            <table class="table">
                <thead>
                    <tr>
                        <th>BOM Name</th>
                        <th>Version</th>
                        <th>Components</th>
                        <th>Last Updated</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Automotive_Harness_Master_2024</td>
                        <td>v2.1</td>
                        <td>1,247</td>
                        <td>2024-01-15 14:32</td>
                        <td><span class="status-badge status-active">Active</span></td>
                        <td>
                            <button class="action-btn">View</button>
                            <button class="action-btn">Edit</button>
                            <button class="action-btn">Export</button>
                        </td>
                    </tr>
                    <tr>
                        <td>Wire_Assembly_Components</td>
                        <td>v1.8</td>
                        <td>892</td>
                        <td>2024-01-14 09:15</td>
                        <td><span class="status-badge status-active">Active</span></td>
                        <td>
                            <button class="action-btn">View</button>
                            <button class="action-btn">Edit</button>
                            <button class="action-btn">Export</button>
                        </td>
                    </tr>
                    <tr>
                        <td>Connector_Specifications_Q1</td>
                        <td>v1.3</td>
                        <td>456</td>
                        <td>2024-01-13 16:45</td>
                        <td><span class="status-badge status-pending">Review</span></td>
                        <td>
                            <button class="action-btn">View</button>
                            <button class="action-btn">Edit</button>
                            <button class="action-btn">Export</button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>

    <script>
        document.getElementById('file-input').addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                alert('File selected: ' + file.name + '\\nIn a production system, this would be uploaded and processed.');
            }
        });
    </script>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(master_bom_html.encode())

    def serve_processing_page(self):
        """Serve the data processing page"""
        processing_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Processing - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }

        .navbar {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }

        .navbar-brand { display: flex; align-items: center; gap: 1rem; }
        .logo { width: 40px; height: 40px; background: var(--yazaki-red); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white; }
        .navbar-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); }
        .nav-links { display: flex; gap: 2rem; }
        .nav-link { color: var(--yazaki-dark-gray); text-decoration: none; font-weight: 500; padding: 0.5rem 1rem; border-radius: 6px; transition: all 0.3s ease; }
        .nav-link:hover, .nav-link.active { background: var(--yazaki-red); color: white; }

        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        .page-header { margin-bottom: 2rem; }
        .page-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .page-subtitle { color: var(--yazaki-dark-gray); font-size: 1.1rem; }

        .processing-grid { display: grid; grid-template-columns: 1fr 400px; gap: 2rem; }

        .card { background: white; border-radius: 12px; padding: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); margin-bottom: 2rem; }
        .card-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); margin-bottom: 1rem; }

        .upload-area { border: 2px dashed var(--yazaki-border); border-radius: 12px; padding: 3rem; text-align: center; background: var(--yazaki-gray); transition: all 0.3s ease; cursor: pointer; }
        .upload-area:hover { border-color: var(--yazaki-red); background: rgba(196, 30, 58, 0.05); }
        .upload-icon { font-size: 1rem; font-weight: 700; color: white; background: var(--yazaki-red); width: 60px; height: 60px; border-radius: 8px; display: flex; align-items: center; justify-content: center; margin: 0 auto 1rem auto; letter-spacing: 1px; }
        .upload-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .upload-desc { color: var(--yazaki-dark-gray); margin-bottom: 1.5rem; }

        .form-group { margin: 1.5rem 0; }
        .form-group label { display: block; margin-bottom: 0.5rem; font-weight: 500; color: var(--yazaki-blue); }
        .form-group select, .form-group input { width: 100%; padding: 1rem; border: 2px solid var(--yazaki-border); border-radius: 8px; font-size: 1rem; }

        .btn { background: linear-gradient(135deg, var(--yazaki-red), #A01729); color: white; border: none; padding: 0.875rem 2rem; border-radius: 8px; cursor: pointer; font-size: 1rem; font-weight: 500; transition: all 0.3s ease; }
        .btn:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }

        .progress-card { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); margin-bottom: 1rem; }
        .progress-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
        .progress-title { font-weight: 600; color: var(--yazaki-blue); }
        .progress-status { padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.75rem; font-weight: 500; }
        .status-processing { background: rgba(59, 130, 246, 0.1); color: #3B82F6; }
        .status-completed { background: rgba(16, 185, 129, 0.1); color: #10B981; }
        .status-pending { background: rgba(245, 158, 11, 0.1); color: #F59E0B; }

        .progress-bar { width: 100%; height: 8px; background: var(--yazaki-border); border-radius: 4px; overflow: hidden; margin: 1rem 0; }
        .progress-fill { height: 100%; background: linear-gradient(90deg, var(--yazaki-red), var(--yazaki-blue)); transition: width 0.3s ease; }

        .job-details { font-size: 0.875rem; color: var(--yazaki-dark-gray); }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Component Data Management</div>
        </div>
        <div class="nav-links">
            <a href="/" class="nav-link">Dashboard</a>
            <a href="/master-bom" class="nav-link">Master BOM</a>
            <a href="/processing" class="nav-link active">Processing</a>
            <a href="/reports" class="nav-link">Reports</a>
        </div>
    </nav>

    <div class="container">
        <div class="page-header">
            <h1 class="page-title">Data Processing Center</h1>
            <p class="page-subtitle">Process and enrich component data files with Master BOM information</p>
        </div>

        <div class="processing-grid">
            <div class="main-content">
                <div class="card">
                    <h3 class="card-title">Upload Data File for Processing</h3>
                    <div class="upload-area" onclick="document.getElementById('data-file-input').click()">
                        <div class="upload-icon">DATA</div>
                        <div class="upload-title">Drop component data file here</div>
                        <div class="upload-desc">Excel or CSV files containing component part numbers</div>
                        <button class="btn">Select File</button>
                        <input type="file" id="data-file-input" accept=".xlsx,.xls,.csv" style="display: none;">
                    </div>

                    <div class="form-group">
                        <label for="master-bom-select">Select Master BOM</label>
                        <select id="master-bom-select">
                            <option value="">Choose Master BOM for enrichment...</option>
                            <option value="automotive-harness">Automotive Harness Master 2024</option>
                            <option value="wire-assembly">Wire Assembly Components</option>
                            <option value="connector-specs">Connector Specifications Q1</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label for="part-column">Part Number Column</label>
                        <input type="text" id="part-column" placeholder="Auto-detected from file headers" readonly>
                    </div>

                    <button class="btn" onclick="startProcessing()">Start Processing</button>
                </div>
            </div>

            <div class="sidebar">
                <div class="card">
                    <h3 class="card-title">Active Processing Jobs</h3>

                    <div class="progress-card">
                        <div class="progress-header">
                            <div class="progress-title">Wire_Assembly_Parts.csv</div>
                            <div class="progress-status status-processing">Processing</div>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: 67%"></div>
                        </div>
                        <div class="job-details">
                            Started: 14:15 | 892 components | 67% complete
                        </div>
                    </div>

                    <div class="progress-card">
                        <div class="progress-header">
                            <div class="progress-title">Connector_Data_Jan.xlsx</div>
                            <div class="progress-status status-pending">Queued</div>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: 0%"></div>
                        </div>
                        <div class="job-details">
                            Queued: 14:20 | 456 components | Waiting to start
                        </div>
                    </div>
                </div>

                <div class="card">
                    <h3 class="card-title">Recent Completions</h3>

                    <div class="progress-card">
                        <div class="progress-header">
                            <div class="progress-title">Harness_Components.xlsx</div>
                            <div class="progress-status status-completed">Completed</div>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: 100%"></div>
                        </div>
                        <div class="job-details">
                            Completed: 14:32 | 1,247 components | 95.2% match rate
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('data-file-input').addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                document.getElementById('part-column').value = 'Part_Number (detected)';
                alert('File selected: ' + file.name + '\\nPart number column auto-detected.');
            }
        });

        function startProcessing() {
            const file = document.getElementById('data-file-input').files[0];
            const masterBom = document.getElementById('master-bom-select').value;

            if (!file) {
                alert('Please select a data file to process.');
                return;
            }

            if (!masterBom) {
                alert('Please select a Master BOM for enrichment.');
                return;
            }

            alert('Processing started!\\nFile: ' + file.name + '\\nMaster BOM: ' + masterBom + '\\n\\nIn a production system, this would start the enrichment process.');
        }
    </script>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(processing_html.encode())

    def serve_reports_page(self):
        """Serve the reports and analytics page"""
        reports_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reports & Analytics - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }

        .navbar {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }

        .navbar-brand { display: flex; align-items: center; gap: 1rem; }
        .logo { width: 40px; height: 40px; background: var(--yazaki-red); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white; }
        .navbar-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); }
        .nav-links { display: flex; gap: 2rem; }
        .nav-link { color: var(--yazaki-dark-gray); text-decoration: none; font-weight: 500; padding: 0.5rem 1rem; border-radius: 6px; transition: all 0.3s ease; }
        .nav-link:hover, .nav-link.active { background: var(--yazaki-red); color: white; }

        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        .page-header { margin-bottom: 2rem; }
        .page-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .page-subtitle { color: var(--yazaki-dark-gray); font-size: 1.1rem; }

        .metrics-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.5rem; margin-bottom: 2rem; }
        .metric-card { background: white; border-radius: 12px; padding: 2rem; text-align: center; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); position: relative; overflow: hidden; }
        .metric-card::before { content: ''; position: absolute; top: 0; left: 0; right: 0; height: 4px; background: linear-gradient(90deg, var(--yazaki-red), var(--yazaki-blue)); }
        .metric-value { font-size: 2.5rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .metric-label { color: var(--yazaki-dark-gray); font-size: 0.875rem; font-weight: 500; text-transform: uppercase; }
        .metric-change { font-size: 0.875rem; margin-top: 0.5rem; }
        .metric-change.positive { color: #10B981; }
        .metric-change.negative { color: #EF4444; }

        .reports-grid { display: grid; grid-template-columns: 2fr 1fr; gap: 2rem; }
        .card { background: white; border-radius: 12px; padding: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); margin-bottom: 2rem; }
        .card-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); margin-bottom: 1.5rem; }

        .chart-placeholder { height: 300px; background: var(--yazaki-gray); border-radius: 8px; display: flex; align-items: center; justify-content: center; color: var(--yazaki-dark-gray); font-size: 1.1rem; margin-bottom: 1rem; }

        .table { width: 100%; border-collapse: collapse; }
        .table th, .table td { padding: 1rem; text-align: left; border-bottom: 1px solid var(--yazaki-border); }
        .table th { background: var(--yazaki-gray); font-weight: 600; color: var(--yazaki-blue); font-size: 0.875rem; text-transform: uppercase; }

        .btn { background: linear-gradient(135deg, var(--yazaki-red), #A01729); color: white; border: none; padding: 0.875rem 2rem; border-radius: 8px; cursor: pointer; font-size: 1rem; font-weight: 500; transition: all 0.3s ease; margin-right: 1rem; }
        .btn:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
        .btn-secondary { background: linear-gradient(135deg, var(--yazaki-blue), #2E5984); }

        .filter-section { background: white; border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); }
        .filter-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; align-items: end; }
        .form-group { margin: 0; }
        .form-group label { display: block; margin-bottom: 0.5rem; font-weight: 500; color: var(--yazaki-blue); font-size: 0.875rem; }
        .form-group select, .form-group input { width: 100%; padding: 0.75rem; border: 2px solid var(--yazaki-border); border-radius: 8px; font-size: 0.875rem; }

        .quality-indicator { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 0.5rem; }
        .quality-excellent { background: #10B981; }
        .quality-good { background: #3B82F6; }
        .quality-warning { background: #F59E0B; }
        .quality-poor { background: #EF4444; }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Component Data Management</div>
        </div>
        <div class="nav-links">
            <a href="/" class="nav-link">Dashboard</a>
            <a href="/master-bom" class="nav-link">Master BOM</a>
            <a href="/processing" class="nav-link">Processing</a>
            <a href="/reports" class="nav-link active">Reports</a>
        </div>
    </nav>

    <div class="container">
        <div class="page-header">
            <h1 class="page-title">Reports & Analytics</h1>
            <p class="page-subtitle">Quality metrics, processing statistics, and operational insights</p>
        </div>

        <div class="filter-section">
            <div class="filter-grid">
                <div class="form-group">
                    <label for="date-range">Date Range</label>
                    <select id="date-range">
                        <option value="today">Today</option>
                        <option value="week" selected>This Week</option>
                        <option value="month">This Month</option>
                        <option value="quarter">This Quarter</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="bom-filter">Master BOM</label>
                    <select id="bom-filter">
                        <option value="all">All BOMs</option>
                        <option value="automotive">Automotive Harness</option>
                        <option value="wire">Wire Assembly</option>
                        <option value="connector">Connectors</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="quality-filter">Quality Threshold</label>
                    <select id="quality-filter">
                        <option value="all">All Results</option>
                        <option value="95">95%+ Match Rate</option>
                        <option value="90">90%+ Match Rate</option>
                        <option value="below90">Below 90%</option>
                    </select>
                </div>
                <div class="form-group">
                    <button class="btn">Apply Filters</button>
                    <button class="btn btn-secondary">Export Report</button>
                </div>
            </div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-value">2,847</div>
                <div class="metric-label">Components Processed</div>
                <div class="metric-change positive">+12% vs last week</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">96.8%</div>
                <div class="metric-label">Average Match Rate</div>
                <div class="metric-change positive">+2.1% improvement</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">1.8m</div>
                <div class="metric-label">Avg Processing Time</div>
                <div class="metric-change negative">+15s vs target</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">99.2%</div>
                <div class="metric-label">System Uptime</div>
                <div class="metric-change positive">Above SLA target</div>
            </div>
        </div>

        <div class="reports-grid">
            <div class="main-reports">
                <div class="card">
                    <h3 class="card-title">Processing Volume Trends</h3>
                    <div class="chart-placeholder">
                        [CHART] Processing volume chart would be displayed here<br>
                        Showing daily component processing volumes over time
                    </div>
                    <p style="color: var(--yazaki-dark-gray); font-size: 0.875rem;">
                        Peak processing: 1,247 components on Jan 15 | Average: 847 components/day
                    </p>
                </div>

                <div class="card">
                    <h3 class="card-title">Quality Analysis by BOM Type</h3>
                    <table class="table">
                        <thead>
                            <tr>
                                <th>BOM Type</th>
                                <th>Files Processed</th>
                                <th>Components</th>
                                <th>Match Rate</th>
                                <th>Quality Score</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>Automotive Harness</td>
                                <td>24</td>
                                <td>1,247</td>
                                <td>97.2%</td>
                                <td><span class="quality-indicator quality-excellent"></span>Excellent</td>
                            </tr>
                            <tr>
                                <td>Wire Assembly</td>
                                <td>18</td>
                                <td>892</td>
                                <td>95.8%</td>
                                <td><span class="quality-indicator quality-good"></span>Good</td>
                            </tr>
                            <tr>
                                <td>Connector Specs</td>
                                <td>12</td>
                                <td>456</td>
                                <td>94.1%</td>
                                <td><span class="quality-indicator quality-good"></span>Good</td>
                            </tr>
                            <tr>
                                <td>Engine Components</td>
                                <td>8</td>
                                <td>252</td>
                                <td>89.3%</td>
                                <td><span class="quality-indicator quality-warning"></span>Review Needed</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="sidebar-reports">
                <div class="card">
                    <h3 class="card-title">Quality Distribution</h3>
                    <div class="chart-placeholder" style="height: 200px;">
                        [CHART] Quality distribution pie chart<br>
                        Match rate categories
                    </div>
                    <div style="margin-top: 1rem;">
                        <div style="margin-bottom: 0.5rem;">
                            <span class="quality-indicator quality-excellent"></span>
                            <span style="font-size: 0.875rem;">95-100%: 68% of files</span>
                        </div>
                        <div style="margin-bottom: 0.5rem;">
                            <span class="quality-indicator quality-good"></span>
                            <span style="font-size: 0.875rem;">90-95%: 24% of files</span>
                        </div>
                        <div style="margin-bottom: 0.5rem;">
                            <span class="quality-indicator quality-warning"></span>
                            <span style="font-size: 0.875rem;">85-90%: 6% of files</span>
                        </div>
                        <div>
                            <span class="quality-indicator quality-poor"></span>
                            <span style="font-size: 0.875rem;">Below 85%: 2% of files</span>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <h3 class="card-title">Recent Issues</h3>
                    <div style="font-size: 0.875rem; color: var(--yazaki-dark-gray);">
                        <div style="margin-bottom: 1rem; padding: 1rem; background: rgba(245, 158, 11, 0.05); border-left: 4px solid #F59E0B; border-radius: 4px;">
                            <strong>Low Match Rate Alert</strong><br>
                            Engine_Parts_Jan.xlsx - 89.3% match rate<br>
                            <em>Jan 15, 14:32</em>
                        </div>
                        <div style="margin-bottom: 1rem; padding: 1rem; background: rgba(16, 185, 129, 0.05); border-left: 4px solid #10B981; border-radius: 4px;">
                            <strong>Quality Milestone</strong><br>
                            72 hours of 95%+ match rates<br>
                            <em>Jan 15, 12:00</em>
                        </div>
                        <div style="padding: 1rem; background: rgba(59, 130, 246, 0.05); border-left: 4px solid #3B82F6; border-radius: 4px;">
                            <strong>System Update</strong><br>
                            Processing engine optimized<br>
                            <em>Jan 14, 18:00</em>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(reports_html.encode())

    def serve_sharepoint_page(self):
        """Serve the SharePoint-style document library page"""
        sharepoint_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Library - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }

        .navbar {
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }

        .navbar-brand { display: flex; align-items: center; gap: 1rem; }
        .logo { width: 40px; height: 40px; background: var(--yazaki-red); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white; }
        .navbar-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); }
        .nav-links { display: flex; gap: 2rem; }
        .nav-link { color: var(--yazaki-dark-gray); text-decoration: none; font-weight: 500; padding: 0.5rem 1rem; border-radius: 6px; transition: all 0.3s ease; }
        .nav-link:hover, .nav-link.active { background: var(--yazaki-red); color: white; }

        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        .page-header { margin-bottom: 2rem; }
        .page-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .page-subtitle { color: var(--yazaki-dark-gray); font-size: 1.1rem; }

        .sharepoint-layout { display: grid; grid-template-columns: 250px 1fr; gap: 2rem; height: calc(100vh - 200px); }

        .sidebar {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            height: fit-content;
        }

        .sidebar-section {
            margin-bottom: 2rem;
        }

        .sidebar-title {
            font-size: 1rem;
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 1rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .library-list {
            list-style: none;
        }

        .library-item {
            padding: 0.75rem;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .library-item:hover, .library-item.active {
            background: var(--yazaki-gray);
            color: var(--yazaki-red);
        }

        .library-icon {
            width: 20px;
            height: 20px;
            background: var(--yazaki-red);
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 0.75rem;
            font-weight: 600;
        }

        .main-content {
            background: white;
            border-radius: 12px;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            display: flex;
            flex-direction: column;
        }

        .content-header {
            padding: 1.5rem;
            border-bottom: 1px solid var(--yazaki-border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .content-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--yazaki-blue);
        }

        .toolbar {
            display: flex;
            gap: 1rem;
            align-items: center;
        }

        .btn {
            background: linear-gradient(135deg, var(--yazaki-red), #A01729);
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.875rem;
            font-weight: 500;
            transition: all 0.3s ease;
        }

        .btn:hover {
            transform: translateY(-1px);
            box-shadow: var(--shadow-md);
        }

        .btn-secondary {
            background: linear-gradient(135deg, var(--yazaki-blue), #2E5984);
        }

        .btn-outline {
            background: white;
            color: var(--yazaki-blue);
            border: 1px solid var(--yazaki-border);
        }

        .search-box {
            padding: 0.75rem;
            border: 1px solid var(--yazaki-border);
            border-radius: 6px;
            font-size: 0.875rem;
            width: 300px;
        }

        .file-list {
            flex: 1;
            overflow-y: auto;
        }

        .file-list-header {
            display: grid;
            grid-template-columns: 40px 1fr 120px 120px 150px 100px;
            gap: 1rem;
            padding: 1rem 1.5rem;
            background: var(--yazaki-gray);
            border-bottom: 1px solid var(--yazaki-border);
            font-weight: 600;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .file-item {
            display: grid;
            grid-template-columns: 40px 1fr 120px 120px 150px 100px;
            gap: 1rem;
            padding: 1rem 1.5rem;
            border-bottom: 1px solid var(--yazaki-border);
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .file-item:hover {
            background: var(--yazaki-gray);
        }

        .file-icon {
            width: 32px;
            height: 32px;
            background: var(--yazaki-blue);
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 0.75rem;
            font-weight: 600;
        }

        .file-name {
            font-weight: 500;
            color: var(--yazaki-text);
        }

        .file-meta {
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
        }

        .status-badge {
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
        }

        .status-published {
            background: rgba(16, 185, 129, 0.1);
            color: #10B981;
        }

        .status-draft {
            background: rgba(245, 158, 11, 0.1);
            color: #F59E0B;
        }

        .status-checkout {
            background: rgba(239, 68, 68, 0.1);
            color: #EF4444;
        }

        .action-menu {
            position: relative;
        }

        .action-btn {
            background: white;
            border: 1px solid var(--yazaki-border);
            color: var(--yazaki-blue);
            cursor: pointer;
            padding: 0.25rem 0.75rem;
            border-radius: 4px;
            transition: all 0.3s ease;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            min-width: 50px;
            height: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .action-btn:hover:not(:disabled) {
            background: var(--yazaki-blue);
            color: white;
            border-color: var(--yazaki-blue);
        }

        .action-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        .upload-area {
            border: 2px dashed var(--yazaki-border);
            border-radius: 12px;
            padding: 3rem;
            text-align: center;
            margin: 2rem;
            background: var(--yazaki-gray);
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .upload-area:hover {
            border-color: var(--yazaki-red);
            background: rgba(196, 30, 58, 0.05);
        }

        .upload-icon {
            font-size: 1rem;
            font-weight: 700;
            color: white;
            background: var(--yazaki-red);
            width: 60px;
            height: 60px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            letter-spacing: 1px;
        }

        .upload-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 0.5rem;
        }

        .upload-desc {
            color: var(--yazaki-dark-gray);
            margin-bottom: 1.5rem;
        }

        .breadcrumb {
            padding: 1rem 1.5rem;
            background: var(--yazaki-gray);
            border-bottom: 1px solid var(--yazaki-border);
            font-size: 0.875rem;
        }

        .breadcrumb a {
            color: var(--yazaki-blue);
            text-decoration: none;
        }

        .breadcrumb a:hover {
            text-decoration: underline;
        }

        .version-info {
            font-size: 0.75rem;
            color: var(--yazaki-dark-gray);
        }

        @media (max-width: 1024px) {
            .sharepoint-layout {
                grid-template-columns: 1fr;
            }

            .sidebar {
                order: 2;
            }

            .file-list-header,
            .file-item {
                grid-template-columns: 40px 1fr 100px 80px;
                gap: 0.5rem;
            }

            .file-list-header .hide-mobile,
            .file-item .hide-mobile {
                display: none;
            }
        }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Component Data Management</div>
        </div>
        <div class="nav-links">
            <a href="/" class="nav-link">Dashboard</a>
            <a href="/master-bom" class="nav-link">Master BOM</a>
            <a href="/processing" class="nav-link">Processing</a>
            <a href="/reports" class="nav-link">Reports</a>
            <a href="/sharepoint" class="nav-link active">Document Library</a>
        </div>
    </nav>

    <div class="container">
        <div class="page-header">
            <h1 class="page-title">Document Library</h1>
            <p class="page-subtitle">Collaborative document management and file sharing</p>
        </div>

        <div class="sharepoint-layout">
            <div class="sidebar">
                <div class="sidebar-section">
                    <h3 class="sidebar-title">Document Libraries</h3>
                    <ul class="library-list">
                        <li class="library-item active" onclick="selectLibrary('master-bom')">
                            <div class="library-icon">BOM</div>
                            <span>Master BOM Files</span>
                        </li>
                        <li class="library-item" onclick="selectLibrary('processing')">
                            <div class="library-icon">PRO</div>
                            <span>Processing Files</span>
                        </li>
                        <li class="library-item" onclick="selectLibrary('reports')">
                            <div class="library-icon">RPT</div>
                            <span>Reports & Analytics</span>
                        </li>
                        <li class="library-item" onclick="selectLibrary('shared')">
                            <div class="library-icon">SHR</div>
                            <span>Shared Documents</span>
                        </li>
                        <li class="library-item" onclick="selectLibrary('templates')">
                            <div class="library-icon">TPL</div>
                            <span>Templates</span>
                        </li>
                        <li class="library-item" onclick="selectLibrary('quality')">
                            <div class="library-icon">QUA</div>
                            <span>Quality Documents</span>
                        </li>
                    </ul>
                </div>

                <div class="sidebar-section">
                    <h3 class="sidebar-title">Quick Actions</h3>
                    <button class="btn" onclick="uploadFile()" style="width: 100%; margin-bottom: 0.5rem;">Upload File</button>
                    <button class="btn btn-secondary" onclick="createFolder()" style="width: 100%; margin-bottom: 0.5rem;">New Folder</button>
                    <button class="btn btn-outline" onclick="shareLibrary()" style="width: 100%;">Share Library</button>
                </div>

                <div class="sidebar-section">
                    <h3 class="sidebar-title">Recent Activity</h3>
                    <div style="font-size: 0.875rem; color: var(--yazaki-dark-gray);">
                        <div style="margin-bottom: 0.5rem;">
                            <strong>Harness_Specs.xlsx</strong><br>
                            Modified by John Smith<br>
                            <em>2 hours ago</em>
                        </div>
                        <div style="margin-bottom: 0.5rem;">
                            <strong>Quality_Report_Q1.pdf</strong><br>
                            Uploaded by Sarah Johnson<br>
                            <em>4 hours ago</em>
                        </div>
                        <div>
                            <strong>Wire_Assembly_Template.xlsx</strong><br>
                            Checked out by Mike Chen<br>
                            <em>1 day ago</em>
                        </div>
                    </div>
                </div>
            </div>

            <div class="main-content">
                <div class="content-header">
                    <h2 class="content-title" id="library-title">Master BOM Files</h2>
                    <div class="toolbar">
                        <input type="text" class="search-box" placeholder="Search documents..." id="search-input">
                        <button class="btn" onclick="uploadFile()">Upload</button>
                        <button class="btn btn-secondary" onclick="newDocument()">New</button>
                        <button class="action-btn" onclick="toggleView()">⋮</button>
                    </div>
                </div>

                <div class="breadcrumb">
                    <a href="#" onclick="navigateToRoot()">Document Library</a> >
                    <a href="#" onclick="selectLibrary('master-bom')">Master BOM Files</a>
                </div>

                <div class="file-list" id="file-list">
                    <div class="file-list-header">
                        <div></div>
                        <div>Name</div>
                        <div>Modified</div>
                        <div>Size</div>
                        <div class="hide-mobile">Modified By</div>
                        <div>Status</div>
                    </div>

                    <div class="file-item">
                        <div class="file-icon">XLS</div>
                        <div>
                            <div class="file-name">Automotive_Harness_Master_2024.xlsx</div>
                            <div class="version-info">Version 2.1</div>
                        </div>
                        <div class="file-meta">Jan 15, 14:32</div>
                        <div class="file-meta">2.4 MB</div>
                        <div class="file-meta hide-mobile">John Smith</div>
                        <div>
                            <span class="status-badge status-published">Published</span>
                            <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                                <button class="action-btn" onclick="viewDocument('harness-master')" title="View">View</button>
                                <button class="action-btn" onclick="editDocument('harness-master')" title="Edit">Edit</button>
                                <button class="action-btn" onclick="exportDocument('harness-master')" title="Export">Export</button>
                            </div>
                        </div>
                    </div>

                    <div class="file-item">
                        <div class="file-icon">XLS</div>
                        <div>
                            <div class="file-name">Wire_Assembly_Components.xlsx</div>
                            <div class="version-info">Version 1.8 (Checked out)</div>
                        </div>
                        <div class="file-meta">Jan 14, 09:15</div>
                        <div class="file-meta">1.8 MB</div>
                        <div class="file-meta hide-mobile">Sarah Johnson</div>
                        <div>
                            <span class="status-badge status-checkout">Checked Out</span>
                            <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                                <button class="action-btn" onclick="viewDocument('wire-assembly')" title="View">View</button>
                                <button class="action-btn" onclick="editDocument('wire-assembly')" title="Edit" disabled>Edit</button>
                                <button class="action-btn" onclick="exportDocument('wire-assembly')" title="Export">Export</button>
                            </div>
                        </div>
                    </div>

                    <div class="file-item">
                        <div class="file-icon">XLS</div>
                        <div>
                            <div class="file-name">Connector_Specifications_Q1.xlsx</div>
                            <div class="version-info">Version 1.3</div>
                        </div>
                        <div class="file-meta">Jan 13, 16:45</div>
                        <div class="file-meta">892 KB</div>
                        <div class="file-meta hide-mobile">Mike Chen</div>
                        <div>
                            <span class="status-badge status-draft">Draft</span>
                            <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                                <button class="action-btn" onclick="viewDocument('connector-specs')" title="View">View</button>
                                <button class="action-btn" onclick="editDocument('connector-specs')" title="Edit">Edit</button>
                                <button class="action-btn" onclick="exportDocument('connector-specs')" title="Export">Export</button>
                            </div>
                        </div>
                    </div>

                    <div class="file-item">
                        <div class="file-icon">PDF</div>
                        <div>
                            <div class="file-name">Engine_Components_Specification.pdf</div>
                            <div class="version-info">Version 1.0</div>
                        </div>
                        <div class="file-meta">Jan 12, 11:20</div>
                        <div class="file-meta">3.2 MB</div>
                        <div class="file-meta hide-mobile">Lisa Wang</div>
                        <div>
                            <span class="status-badge status-published">Published</span>
                            <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                                <button class="action-btn" onclick="viewDocument('engine-components')" title="View">View</button>
                                <button class="action-btn" onclick="editDocument('engine-components')" title="Edit">Edit</button>
                                <button class="action-btn" onclick="exportDocument('engine-components')" title="Export">Export</button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentLibrary = 'master-bom';

        function selectLibrary(libraryId) {
            // Update active library
            document.querySelectorAll('.library-item').forEach(item => {
                item.classList.remove('active');
            });
            event.target.closest('.library-item').classList.add('active');

            currentLibrary = libraryId;

            // Update library title and content
            const titles = {
                'master-bom': 'Master BOM Files',
                'processing': 'Processing Files',
                'reports': 'Reports & Analytics',
                'shared': 'Shared Documents',
                'templates': 'Templates',
                'quality': 'Quality Documents'
            };

            document.getElementById('library-title').textContent = titles[libraryId];

            // Simulate loading different file lists
            loadLibraryFiles(libraryId);
        }

        function loadLibraryFiles(libraryId) {
            const fileList = document.getElementById('file-list');
            const header = fileList.querySelector('.file-list-header');

            // Clear current files
            fileList.innerHTML = '';
            fileList.appendChild(header);

            // Map library names to IDs
            const libraryIdMap = {
                'master-bom': 1,
                'processing': 2,
                'reports': 3,
                'shared': 4,
                'templates': 5,
                'quality': 6
            };

            const actualLibraryId = libraryIdMap[libraryId] || 1;

            // Fetch real data from API
            fetch(`/api/libraries/${actualLibraryId}/documents`)
                .then(response => response.json())
                .then(documents => {
                    documents.forEach(doc => {
                        const fileItem = document.createElement('div');
                        fileItem.className = 'file-item';

                        const statusClass = doc.status === 'published' ? 'status-published' :
                                          doc.is_checked_out ? 'status-checkout' : 'status-draft';
                        const statusText = doc.status === 'published' ? 'Published' :
                                         doc.is_checked_out ? 'Checked Out' : 'Draft';

                        const editDisabled = doc.is_checked_out ? 'disabled' : '';
                        const fileIcon = getFileIcon(doc.content_type);
                        const fileSize = formatFileSize(doc.file_size);
                        const modifiedDate = formatDate(doc.modified_at || doc.created_at);
                        const version = doc.is_checked_out ?
                            `${doc.version_major}.${doc.version_minor} (Checked out)` :
                            `${doc.version_major}.${doc.version_minor}`;

                        fileItem.innerHTML = `
                            <div class="file-icon">${fileIcon}</div>
                            <div>
                                <div class="file-name">${doc.name}</div>
                                <div class="version-info">Version ${version}</div>
                            </div>
                            <div class="file-meta">${modifiedDate}</div>
                            <div class="file-meta">${fileSize}</div>
                            <div class="file-meta hide-mobile">${doc.modifier_name || doc.creator_name}</div>
                            <div>
                                <span class="status-badge ${statusClass}">${statusText}</span>
                                <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                                    <button class="action-btn" onclick="viewDocument(${doc.id})" title="View">View</button>
                                    <button class="action-btn" onclick="editDocument(${doc.id})" title="Edit" ${editDisabled}>Edit</button>
                                    <button class="action-btn" onclick="exportDocument(${doc.id})" title="Export">Export</button>
                                </div>
                            </div>
                        `;

                        fileList.appendChild(fileItem);
                    });
                })
                .catch(error => {
                    console.error('Error loading documents:', error);
                    // Fallback to sample data
                    loadSampleFiles(libraryId, fileList, header);
                });
        }

        function loadSampleFiles(libraryId, fileList, header) {
            // Fallback sample files for different libraries
            const libraryFiles = {
                'master-bom': [
                    { name: 'Automotive_Harness_Master_2024.xlsx', version: '2.1', modified: 'Jan 15, 14:32', size: '2.4 MB', author: 'John Smith', status: 'published', icon: 'XLS' },
                    { name: 'Wire_Assembly_Components.xlsx', version: '1.8 (Checked out)', modified: 'Jan 14, 09:15', size: '1.8 MB', author: 'Sarah Johnson', status: 'checkout', icon: 'XLS' },
                    { name: 'Connector_Specifications_Q1.xlsx', version: '1.3', modified: 'Jan 13, 16:45', size: '892 KB', author: 'Mike Chen', status: 'draft', icon: 'XLS' }
                ],
                'processing': [
                    { name: 'Component_Data_Batch_01.csv', version: '1.0', modified: 'Jan 15, 10:30', size: '1.2 MB', author: 'Processing System', status: 'published', icon: 'CSV' },
                    { name: 'Enriched_Parts_List.xlsx', version: '1.5', modified: 'Jan 14, 16:20', size: '3.1 MB', author: 'Auto Process', status: 'published', icon: 'XLS' }
                ],
                'reports': [
                    { name: 'Quality_Analysis_Q1_2024.pdf', version: '1.0', modified: 'Jan 15, 09:00', size: '2.8 MB', author: 'Quality Team', status: 'published', icon: 'PDF' },
                    { name: 'Processing_Statistics.xlsx', version: '2.3', modified: 'Jan 14, 17:45', size: '1.5 MB', author: 'Analytics Engine', status: 'published', icon: 'XLS' }
                ],
                'shared': [
                    { name: 'Team_Meeting_Notes.docx', version: '1.2', modified: 'Jan 15, 11:15', size: '245 KB', author: 'Team Lead', status: 'published', icon: 'DOC' },
                    { name: 'Project_Guidelines.pdf', version: '1.0', modified: 'Jan 10, 14:00', size: '1.8 MB', author: 'Project Manager', status: 'published', icon: 'PDF' }
                ],
                'templates': [
                    { name: 'BOM_Template_v2.xlsx', version: '2.0', modified: 'Jan 05, 10:00', size: '156 KB', author: 'System Admin', status: 'published', icon: 'XLS' },
                    { name: 'Quality_Report_Template.docx', version: '1.1', modified: 'Dec 28, 15:30', size: '89 KB', author: 'Quality Team', status: 'published', icon: 'DOC' }
                ],
                'quality': [
                    { name: 'ISO_Compliance_Checklist.pdf', version: '1.0', modified: 'Jan 12, 08:30', size: '567 KB', author: 'Quality Manager', status: 'published', icon: 'PDF' },
                    { name: 'Audit_Report_2024.xlsx', version: '1.4', modified: 'Jan 08, 13:20', size: '2.1 MB', author: 'Audit Team', status: 'draft', icon: 'XLS' }
                ]
            };

            const files = libraryFiles[libraryId] || [];

            files.forEach(file => {
                const fileItem = document.createElement('div');
                fileItem.className = 'file-item';

                const statusClass = file.status === 'published' ? 'status-published' :
                                  file.status === 'checkout' ? 'status-checkout' : 'status-draft';
                const statusText = file.status === 'published' ? 'Published' :
                                 file.status === 'checkout' ? 'Checked Out' : 'Draft';

                const editDisabled = file.status === 'checkout' ? 'disabled' : '';
                const fileId = file.name.toLowerCase().replace(/[^a-z0-9]/g, '-');

                fileItem.innerHTML = `
                    <div class="file-icon">${file.icon}</div>
                    <div>
                        <div class="file-name">${file.name}</div>
                        <div class="version-info">Version ${file.version}</div>
                    </div>
                    <div class="file-meta">${file.modified}</div>
                    <div class="file-meta">${file.size}</div>
                    <div class="file-meta hide-mobile">${file.author}</div>
                    <div>
                        <span class="status-badge ${statusClass}">${statusText}</span>
                        <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                            <button class="action-btn" onclick="viewDocument('${fileId}')" title="View">View</button>
                            <button class="action-btn" onclick="editDocument('${fileId}')" title="Edit" ${editDisabled}>Edit</button>
                            <button class="action-btn" onclick="exportDocument('${fileId}')" title="Export">Export</button>
                        </div>
                    </div>
                `;

                fileList.appendChild(fileItem);
            });
        }

        function getFileIcon(contentType) {
            if (contentType && contentType.includes('spreadsheet')) return 'XLS';
            if (contentType && contentType.includes('pdf')) return 'PDF';
            if (contentType && contentType.includes('csv')) return 'CSV';
            if (contentType && contentType.includes('word')) return 'DOC';
            return 'FILE';
        }

        function formatFileSize(bytes) {
            if (!bytes) return 'Unknown';
            const units = ['B', 'KB', 'MB', 'GB'];
            let size = bytes;
            let unitIndex = 0;

            while (size >= 1024 && unitIndex < units.length - 1) {
                size /= 1024;
                unitIndex++;
            }

            return `${size.toFixed(1)} ${units[unitIndex]}`;
        }

        function formatDate(dateString) {
            if (!dateString) return 'Unknown';
            try {
                const date = new Date(dateString);
                return date.toLocaleDateString('en-US', {
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit'
                });
            } catch {
                return dateString;
            }
        }
        }

        function viewDocument(docId) {
            window.open('/document/view/' + docId, '_blank');
        }

        function editDocument(docId) {
            window.open('/document/edit/' + docId, '_blank');
        }

        function exportDocument(docId) {
            // Create a temporary link to trigger download
            const link = document.createElement('a');
            link.href = '/document/export/' + docId;
            link.download = '';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            // Show success message
            setTimeout(() => {
                alert('Download started!\\n\\nThe document is being downloaded to your computer.');
            }, 100);
        }

        function selectFile(fileName) {
            alert('File selected: ' + fileName + '\\n\\nUse the action buttons to:\\n👁️ View - Open document viewer\\n✏️ Edit - Check out and edit\\n📥 Export - Download file');
        }

        function uploadFile() {
            alert('Upload File\\n\\nIn a full implementation, this would open a file upload dialog with:\\n- Drag and drop support\\n- File validation\\n- Metadata entry\\n- Version control options\\n- Permission settings');
        }

        function newDocument() {
            alert('New Document\\n\\nIn a full implementation, this would allow:\\n- Creating new documents from templates\\n- Online document editing\\n- Collaborative authoring\\n- Auto-save functionality');
        }

        function createFolder() {
            alert('Create Folder\\n\\nIn a full implementation, this would:\\n- Create new folders\\n- Set folder permissions\\n- Configure folder settings\\n- Organize document structure');
        }

        function shareLibrary() {
            alert('Share Library\\n\\nIn a full implementation, this would:\\n- Generate sharing links\\n- Set permission levels\\n- Send email invitations\\n- Manage access control');
        }

        function toggleView() {
            alert('View Options\\n\\nIn a full implementation, this would provide:\\n- List/Grid view toggle\\n- Sort options\\n- Filter controls\\n- Column customization');
        }

        function navigateToRoot() {
            alert('Navigate to Root\\n\\nIn a full implementation, this would:\\n- Show all document libraries\\n- Display library statistics\\n- Provide library management options');
        }

        // Search functionality
        document.getElementById('search-input').addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            const fileItems = document.querySelectorAll('.file-item');

            fileItems.forEach(item => {
                const fileName = item.querySelector('.file-name').textContent.toLowerCase();
                if (fileName.includes(searchTerm)) {
                    item.style.display = 'grid';
                } else {
                    item.style.display = 'none';
                }
            });
        });

        // Initialize with default library
        loadLibraryFiles('master-bom');
    </script>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(sharepoint_html.encode())

    def serve_document_view(self, path):
        """Serve document view page"""
        # Extract document ID from path
        doc_id_str = path.split('/')[-1]

        # Try to get document by ID or by name
        try:
            doc_id = int(doc_id_str)
            document = self.demo.get_document(doc_id)
        except ValueError:
            # If not a number, try to find by name pattern
            document = None
            if doc_id_str == "harness-master":
                document = self.demo.get_document(1)
            elif doc_id_str == "wire-assembly":
                document = self.demo.get_document(2)
            elif doc_id_str == "connector-specs":
                document = self.demo.get_document(3)
            elif doc_id_str == "engine-components":
                document = self.demo.get_document(4)

        if not document:
            self.send_error(404, "Document not found")
            return

        view_html = f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Viewer - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }}

        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }}

        .navbar {{
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }}

        .navbar-brand {{ display: flex; align-items: center; gap: 1rem; }}
        .logo {{ width: 40px; height: 40px; background: var(--yazaki-red); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white; }}
        .navbar-title {{ font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); }}

        .container {{ max-width: 1400px; margin: 0 auto; padding: 2rem; }}

        .document-header {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }}

        .doc-title {{
            font-size: 1.75rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 1rem;
        }}

        .doc-meta {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }}

        .meta-item {{
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }}

        .meta-label {{
            font-size: 0.875rem;
            font-weight: 500;
            color: var(--yazaki-dark-gray);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .meta-value {{
            font-weight: 600;
            color: var(--yazaki-text);
        }}

        .doc-actions {{
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
        }}

        .btn {{
            background: linear-gradient(135deg, var(--yazaki-red), #A01729);
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.875rem;
            font-weight: 500;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .btn:hover {{
            transform: translateY(-1px);
            box-shadow: var(--shadow-md);
        }}

        .btn-secondary {{
            background: linear-gradient(135deg, var(--yazaki-blue), #2E5984);
        }}

        .btn-outline {{
            background: white;
            color: var(--yazaki-blue);
            border: 1px solid var(--yazaki-border);
        }}

        .document-content {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            min-height: 600px;
        }}

        .preview-area {{
            border: 2px dashed var(--yazaki-border);
            border-radius: 8px;
            padding: 3rem;
            text-align: center;
            background: var(--yazaki-gray);
            margin-bottom: 2rem;
        }}

        .preview-icon {{
            font-size: 1.5rem;
            font-weight: 700;
            color: white;
            background: var(--yazaki-blue);
            width: 80px;
            height: 80px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            letter-spacing: 1px;
        }}

        .preview-text {{
            font-size: 1.1rem;
            color: var(--yazaki-dark-gray);
            margin-bottom: 1rem;
        }}

        .version-history {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-top: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }}

        .version-title {{
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 1rem;
        }}

        .version-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 1rem;
            border-bottom: 1px solid var(--yazaki-border);
        }}

        .version-item:last-child {{
            border-bottom: none;
        }}

        .version-info {{
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }}

        .version-number {{
            font-weight: 600;
            color: var(--yazaki-blue);
        }}

        .version-meta {{
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
        }}

        .status-badge {{
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
        }}

        .status-current {{
            background: rgba(16, 185, 129, 0.1);
            color: #10B981;
        }}

        .status-previous {{
            background: rgba(107, 114, 128, 0.1);
            color: #6B7280;
        }}
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Document Viewer</div>
        </div>
        <div>
            <a href="/sharepoint" class="btn btn-outline">← Back to Library</a>
        </div>
    </nav>

    <div class="container">
        <div class="document-header">
            <h1 class="doc-title">{document['name']}</h1>

            <div class="doc-meta">
                <div class="meta-item">
                    <span class="meta-label">File Size</span>
                    <span class="meta-value">{self.format_file_size(document['file_size'])}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Version</span>
                    <span class="meta-value">{document['version_major']}.{document['version_minor']}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Last Modified</span>
                    <span class="meta-value">{self.format_datetime(document['modified_at'] or document['created_at'])}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Modified By</span>
                    <span class="meta-value">{document['modifier_name'] or document['creator_name']}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Status</span>
                    <span class="meta-value">{document['status'].title()}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Library</span>
                    <span class="meta-value">{document['library_name']}</span>
                </div>
            </div>

            <div class="doc-actions">
                <a href="/document/edit/{doc_id}" class="btn">Edit Document</a>
                <a href="/document/export/{doc_id}" class="btn btn-secondary">Download</a>
                <button class="btn btn-outline" onclick="checkoutDocument()">Check Out</button>
                <button class="btn btn-outline" onclick="shareDocument()">Share</button>
                <button class="btn btn-outline" onclick="printDocument()">Print</button>
            </div>
        </div>

        <div class="document-content">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1rem;">Document Preview</h3>

            <div class="preview-area">
                <div class="preview-icon">PREVIEW</div>
                <div class="preview-text">{self.get_file_type_name(document['content_type'])} Document Preview</div>
                <p style="color: var(--yazaki-dark-gray); font-size: 0.875rem;">
                    {document['description'] or 'No description available'}
                </p>
                <br>
                <button class="btn" onclick="openFullPreview()">Open Full Preview</button>
            </div>

            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 2rem;">
                <div>
                    <h4 style="color: var(--yazaki-blue); margin-bottom: 1rem;">Document Summary</h4>
                    <ul style="list-style: none; padding: 0;">
                        <li style="padding: 0.5rem 0; border-bottom: 1px solid var(--yazaki-border);">
                            <strong>Total Components:</strong> 1,247
                        </li>
                        <li style="padding: 0.5rem 0; border-bottom: 1px solid var(--yazaki-border);">
                            <strong>Active Projects:</strong> 8
                        </li>
                        <li style="padding: 0.5rem 0; border-bottom: 1px solid var(--yazaki-border);">
                            <strong>Suppliers:</strong> 23
                        </li>
                        <li style="padding: 0.5rem 0; border-bottom: 1px solid var(--yazaki-border);">
                            <strong>Last Validation:</strong> Jan 15, 2024
                        </li>
                        <li style="padding: 0.5rem 0;">
                            <strong>Compliance Status:</strong> ✅ Validated
                        </li>
                    </ul>
                </div>

                <div>
                    <h4 style="color: var(--yazaki-blue); margin-bottom: 1rem;">Recent Comments</h4>
                    <div style="background: var(--yazaki-gray); padding: 1rem; border-radius: 6px; margin-bottom: 1rem;">
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Sarah Johnson</div>
                        <div style="font-size: 0.875rem; color: var(--yazaki-dark-gray); margin-bottom: 0.5rem;">Jan 15, 10:30 AM</div>
                        <div>Updated connector specifications for Project Alpha. All validations passed.</div>
                    </div>
                    <div style="background: var(--yazaki-gray); padding: 1rem; border-radius: 6px;">
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Mike Chen</div>
                        <div style="font-size: 0.875rem; color: var(--yazaki-dark-gray); margin-bottom: 0.5rem;">Jan 14, 3:45 PM</div>
                        <div>Reviewed supplier information. Recommend updating lead times for components C-4471 through C-4480.</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="version-history">
            <h3 class="version-title">Version History</h3>

            <div class="version-item">
                <div class="version-info">
                    <div class="version-number">Version 2.1</div>
                    <div class="version-meta">Modified by John Smith on Jan 15, 2024 14:32</div>
                </div>
                <div>
                    <span class="status-badge status-current">Current</span>
                </div>
            </div>

            <div class="version-item">
                <div class="version-info">
                    <div class="version-number">Version 2.0</div>
                    <div class="version-meta">Modified by Sarah Johnson on Jan 10, 2024 09:15</div>
                </div>
                <div>
                    <span class="status-badge status-previous">Previous</span>
                </div>
            </div>

            <div class="version-item">
                <div class="version-info">
                    <div class="version-number">Version 1.9</div>
                    <div class="version-meta">Modified by Mike Chen on Jan 05, 2024 16:20</div>
                </div>
                <div>
                    <span class="status-badge status-previous">Previous</span>
                </div>
            </div>
        </div>
    </div>

    <script>
        function checkoutDocument() {{
            const docId = getDocumentIdFromUrl();
            if (confirm('Check out this document for editing?\\n\\nThis will prevent others from editing until you check it back in.')) {{
                fetch(`/api/documents/${{docId}}/checkout`, {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }}
                }})
                .then(response => response.json())
                .then(data => {{
                    if (data.success) {{
                        alert('Document checked out successfully!\\n\\nYou can now edit this document. Remember to check it back in when finished.');
                        location.reload();
                    }} else {{
                        alert('Error: ' + data.message);
                    }}
                }})
                .catch(error => {{
                    console.error('Error:', error);
                    alert('Error checking out document');
                }});
            }}
        }}

        function getDocumentIdFromUrl() {{
            const pathParts = window.location.pathname.split('/');
            const docIdStr = pathParts[pathParts.length - 1];

            // Map string IDs to numeric IDs
            const idMap = {{
                'harness-master': 1,
                'wire-assembly': 2,
                'connector-specs': 3,
                'engine-components': 4
            }};

            return idMap[docIdStr] || parseInt(docIdStr) || 1;
        }}

        function shareDocument() {{
            const shareUrl = window.location.origin + '/document/view/{doc_id}';
            if (navigator.share) {{
                navigator.share({{
                    title: 'Automotive_Harness_Master_2024.xlsx',
                    text: 'Shared document from Yazaki Document Library',
                    url: shareUrl
                }});
            }} else {{
                navigator.clipboard.writeText(shareUrl).then(() => {{
                    alert('Share link copied to clipboard!\\n\\n' + shareUrl);
                }});
            }}
        }}

        function printDocument() {{
            alert('Print Document\\n\\nIn a full implementation, this would:\\n- Generate a printable version\\n- Include document metadata\\n- Format for professional printing\\n- Provide print options');
        }}

        function openFullPreview() {{
            alert('Full Preview\\n\\nIn a full implementation, this would:\\n- Open document in online viewer\\n- Support Excel, PDF, Word formats\\n- Allow inline editing\\n- Provide collaboration tools');
        }}
    </script>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(view_html.encode())

    def serve_document_edit(self, path):
        """Serve document edit page"""
        doc_id = path.split('/')[-1]

        edit_html = f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Edit Document - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }}

        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); }}

        .navbar {{
            background: white;
            border-bottom: 1px solid var(--yazaki-border);
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }}

        .navbar-brand {{ display: flex; align-items: center; gap: 1rem; }}
        .logo {{ width: 40px; height: 40px; background: var(--yazaki-red); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white; }}
        .navbar-title {{ font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); }}

        .container {{ max-width: 1400px; margin: 0 auto; padding: 2rem; }}

        .edit-header {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }}

        .edit-title {{
            font-size: 1.75rem;
            font-weight: 700;
            color: var(--yazaki-blue);
            margin-bottom: 1rem;
        }}

        .checkout-info {{
            background: rgba(196, 30, 58, 0.05);
            border: 1px solid var(--yazaki-red);
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 1rem;
        }}

        .checkout-icon {{
            width: 60px;
            height: 24px;
            background: var(--yazaki-red);
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.5px;
        }}

        .edit-actions {{
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
        }}

        .btn {{
            background: linear-gradient(135deg, var(--yazaki-red), #A01729);
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.875rem;
            font-weight: 500;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .btn:hover {{
            transform: translateY(-1px);
            box-shadow: var(--shadow-md);
        }}

        .btn-secondary {{
            background: linear-gradient(135deg, var(--yazaki-blue), #2E5984);
        }}

        .btn-outline {{
            background: white;
            color: var(--yazaki-blue);
            border: 1px solid var(--yazaki-border);
        }}

        .btn-danger {{
            background: linear-gradient(135deg, #DC2626, #B91C1C);
        }}

        .edit-content {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
            margin-bottom: 2rem;
        }}

        .form-group {{
            margin-bottom: 1.5rem;
        }}

        .form-label {{
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: var(--yazaki-blue);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .form-input {{
            width: 100%;
            padding: 1rem;
            border: 2px solid var(--yazaki-border);
            border-radius: 8px;
            font-size: 1rem;
            transition: all 0.3s ease;
        }}

        .form-input:focus {{
            outline: none;
            border-color: var(--yazaki-red);
            box-shadow: 0 0 0 3px rgba(196, 30, 58, 0.1);
        }}

        .form-textarea {{
            min-height: 120px;
            resize: vertical;
        }}

        .file-upload-area {{
            border: 2px dashed var(--yazaki-border);
            border-radius: 8px;
            padding: 2rem;
            text-align: center;
            background: var(--yazaki-gray);
            cursor: pointer;
            transition: all 0.3s ease;
        }}

        .file-upload-area:hover {{
            border-color: var(--yazaki-red);
            background: rgba(196, 30, 58, 0.05);
        }}

        .upload-icon {{
            font-size: 1rem;
            font-weight: 700;
            color: white;
            background: var(--yazaki-blue);
            width: 60px;
            height: 60px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            letter-spacing: 1px;
        }}

        .metadata-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1rem;
        }}

        .version-options {{
            background: var(--yazaki-gray);
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }}

        .version-title {{
            font-weight: 600;
            color: var(--yazaki-blue);
            margin-bottom: 1rem;
        }}

        .radio-group {{
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }}

        .radio-item {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}

        .radio-item input[type="radio"] {{
            width: 18px;
            height: 18px;
            accent-color: var(--yazaki-red);
        }}

        .radio-label {{
            font-weight: 500;
            color: var(--yazaki-text);
        }}

        .radio-desc {{
            font-size: 0.875rem;
            color: var(--yazaki-dark-gray);
            margin-left: 1.75rem;
            margin-top: -0.5rem;
        }}

        .save-section {{
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--yazaki-border);
        }}

        .save-actions {{
            display: flex;
            gap: 1rem;
            justify-content: flex-end;
            flex-wrap: wrap;
        }}
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Document Editor</div>
        </div>
        <div>
            <a href="/document/view/{doc_id}" class="btn btn-outline">← Back to View</a>
        </div>
    </nav>

    <div class="container">
        <div class="edit-header">
            <h1 class="edit-title">Edit: Automotive_Harness_Master_2024.xlsx</h1>

            <div class="checkout-info">
                <div class="checkout-icon">LOCKED</div>
                <div>
                    <strong>Document checked out to you</strong><br>
                    <span style="color: var(--yazaki-dark-gray); font-size: 0.875rem;">
                        Checked out on Jan 15, 2024 at 15:30. Others cannot edit until you check in.
                    </span>
                </div>
            </div>

            <div class="edit-actions">
                <button class="btn" onclick="saveDocument()">Save Changes</button>
                <button class="btn btn-secondary" onclick="previewChanges()">Preview</button>
                <button class="btn btn-outline" onclick="discardChanges()">Discard Changes</button>
                <button class="btn btn-danger" onclick="cancelCheckout()">Cancel Checkout</button>
            </div>
        </div>

        <div class="edit-content">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1.5rem;">Document Properties</h3>

            <div class="metadata-grid">
                <div class="form-group">
                    <label class="form-label">Document Title</label>
                    <input type="text" class="form-input" value="Automotive Harness Master 2024" id="doc-title">
                </div>

                <div class="form-group">
                    <label class="form-label">Document Status</label>
                    <select class="form-input" id="doc-status">
                        <option value="draft">Draft</option>
                        <option value="review">Pending Review</option>
                        <option value="approved">Approved</option>
                        <option value="published" selected>Published</option>
                    </select>
                </div>
            </div>

            <div class="form-group">
                <label class="form-label">Description</label>
                <textarea class="form-input form-textarea" id="doc-description" placeholder="Enter document description...">Master BOM containing 1,247 component specifications for automotive harness manufacturing. Includes part numbers, specifications, supplier information, and project assignments for Q1 2024 production.</textarea>
            </div>

            <div class="form-group">
                <label class="form-label">Tags (comma-separated)</label>
                <input type="text" class="form-input" value="automotive, harness, bom, components, q1-2024" id="doc-tags">
            </div>
        </div>

        <div class="edit-content">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1.5rem;">Upload New Version</h3>

            <div class="file-upload-area" onclick="document.getElementById('file-input').click()">
                <div class="upload-icon">UPLOAD</div>
                <div style="font-weight: 600; color: var(--yazaki-blue); margin-bottom: 0.5rem;">
                    Upload New File Version
                </div>
                <div style="color: var(--yazaki-dark-gray); margin-bottom: 1rem;">
                    Click to select a new file or drag and drop here
                </div>
                <div style="font-size: 0.875rem; color: var(--yazaki-dark-gray);">
                    Supported formats: .xlsx, .xls, .csv, .pdf (Max: 50MB)
                </div>
                <input type="file" id="file-input" accept=".xlsx,.xls,.csv,.pdf" style="display: none;">
            </div>

            <div class="version-options">
                <div class="version-title">Version Type</div>
                <div class="radio-group">
                    <div class="radio-item">
                        <input type="radio" name="version-type" value="minor" id="minor-version" checked>
                        <label class="radio-label" for="minor-version">Minor Version (2.1 → 2.2)</label>
                    </div>
                    <div class="radio-desc">Small changes, bug fixes, or minor updates</div>

                    <div class="radio-item">
                        <input type="radio" name="version-type" value="major" id="major-version">
                        <label class="radio-label" for="major-version">Major Version (2.1 → 3.0)</label>
                    </div>
                    <div class="radio-desc">Significant changes, new features, or structural modifications</div>
                </div>
            </div>

            <div class="form-group">
                <label class="form-label">Version Comment</label>
                <textarea class="form-input form-textarea" id="version-comment" placeholder="Describe the changes made in this version..."></textarea>
            </div>
        </div>

        <div class="save-section">
            <h3 style="color: var(--yazaki-blue); margin-bottom: 1.5rem;">Save Changes</h3>

            <div class="form-group">
                <label class="form-label">Check-in Comment</label>
                <textarea class="form-input form-textarea" id="checkin-comment" placeholder="Describe the changes you made..."></textarea>
            </div>

            <div class="save-actions">
                <button class="btn btn-outline" onclick="saveAsDraft()">Save as Draft</button>
                <button class="btn btn-secondary" onclick="saveAndKeepCheckout()">Save & Keep Editing</button>
                <button class="btn" onclick="saveAndCheckin()">Save & Check In</button>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('file-input').addEventListener('change', function(e) {{
            const file = e.target.files[0];
            if (file) {{
                const uploadArea = document.querySelector('.file-upload-area');
                uploadArea.innerHTML = `
                    <div class="upload-icon">READY</div>
                    <div style="font-weight: 600; color: var(--yazaki-blue); margin-bottom: 0.5rem;">
                        File Selected: ${{file.name}}
                    </div>
                    <div style="color: var(--yazaki-dark-gray); margin-bottom: 1rem;">
                        Size: ${{(file.size / 1024 / 1024).toFixed(2)}} MB
                    </div>
                    <button class="btn btn-outline" onclick="clearFile()">Change File</button>
                `;
            }}
        }});

        function clearFile() {{
            document.getElementById('file-input').value = '';
            location.reload();
        }}

        function saveDocument() {{
            alert('Save Changes\\n\\nChanges saved successfully!\\nDocument metadata and properties have been updated.');
        }}

        function previewChanges() {{
            alert('Preview Changes\\n\\nIn a full implementation, this would:\\n- Show a preview of the updated document\\n- Highlight changes made\\n- Allow review before saving\\n- Compare with previous version');
        }}

        function discardChanges() {{
            if (confirm('Discard all changes?\\n\\nThis will revert all modifications and cannot be undone.')) {{
                alert('Changes discarded. Document reverted to last saved version.');
                window.location.href = '/document/view/{doc_id}';
            }}
        }}

        function cancelCheckout() {{
            if (confirm('Cancel checkout?\\n\\nThis will discard all changes and allow others to edit the document.')) {{
                alert('Checkout cancelled. Document is now available for others to edit.');
                window.location.href = '/document/view/{doc_id}';
            }}
        }}

        function saveAsDraft() {{
            alert('Saved as Draft\\n\\nDocument saved as draft version.\\nChanges are saved but document remains checked out.');
        }}

        function saveAndKeepCheckout() {{
            alert('Saved & Keep Editing\\n\\nChanges saved successfully!\\nDocument remains checked out for continued editing.');
        }}

        function saveAndCheckin() {{
            const comment = document.getElementById('checkin-comment').value;
            if (!comment.trim()) {{
                alert('Please enter a check-in comment describing your changes.');
                return;
            }}

            const docId = getDocumentIdFromUrl();

            fetch(`/api/documents/${{docId}}/checkin`, {{
                method: 'POST',
                headers: {{
                    'Content-Type': 'application/json'
                }},
                body: JSON.stringify({{ comment: comment }})
            }})
            .then(response => response.json())
            .then(data => {{
                if (data.success) {{
                    alert('Saved & Checked In\\n\\nDocument saved and checked in successfully!\\nOthers can now edit the document.');
                    window.location.href = '/document/view/{doc_id}';
                }} else {{
                    alert('Error: ' + data.message);
                }}
            }})
            .catch(error => {{
                console.error('Error:', error);
                alert('Error checking in document');
            }});
        }}

        function getDocumentIdFromUrl() {{
            const pathParts = window.location.pathname.split('/');
            const docIdStr = pathParts[pathParts.length - 1];

            // Map string IDs to numeric IDs
            const idMap = {{
                'harness-master': 1,
                'wire-assembly': 2,
                'connector-specs': 3,
                'engine-components': 4
            }};

            return idMap[docIdStr] || parseInt(docIdStr) || 1;
        }}
    </script>
</body>
</html>
        '''

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(edit_html.encode())

    def serve_document_export(self, path):
        """Serve document export/download functionality"""
        doc_id_str = path.split('/')[-1]

        # Try to get document by ID or by name
        try:
            doc_id = int(doc_id_str)
            document = self.demo.get_document(doc_id)
        except ValueError:
            # If not a number, try to find by name pattern
            document = None
            if doc_id_str == "harness-master":
                document = self.demo.get_document(1)
            elif doc_id_str == "wire-assembly":
                document = self.demo.get_document(2)
            elif doc_id_str == "connector-specs":
                document = self.demo.get_document(3)
            elif doc_id_str == "engine-components":
                document = self.demo.get_document(4)

        if not document:
            self.send_error(404, "Document not found")
            return

        # Get file path
        file_path = os.path.join(self.demo.storage_path, document['file_path'])

        if not os.path.exists(file_path):
            # If file doesn't exist, create sample content
            sample_content = self.demo.create_sample_excel_content()

            self.send_response(200)
            self.send_header('Content-Type', document['content_type'] or 'application/octet-stream')
            self.send_header('Content-Disposition', f'attachment; filename="{document["name"]}"')
            self.send_header('Content-Length', str(len(sample_content.encode())))
            self.end_headers()
            self.wfile.write(sample_content.encode())
        else:
            # Serve the actual file
            try:
                with open(file_path, 'rb') as f:
                    file_content = f.read()

                self.send_response(200)
                self.send_header('Content-Type', document['content_type'] or 'application/octet-stream')
                self.send_header('Content-Disposition', f'attachment; filename="{document["name"]}"')
                self.send_header('Content-Length', str(len(file_content)))
                self.end_headers()
                self.wfile.write(file_content)

            except Exception as e:
                self.send_error(500, f"Error reading file: {str(e)}")
    
    def handle_login(self):
        """Handle login request"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode())
            email = data.get('email')
            password = data.get('password')

            user = self.demo.authenticate_user(email, password)

            if user and "error" not in user:
                response = {
                    "success": True,
                    "message": "Login successful",
                    "user": user
                }
            elif user and "error" in user:
                response = {
                    "success": False,
                    "message": user["error"],
                    "status": user["status"]
                }
            else:
                response = {
                    "success": False,
                    "message": "Invalid credentials"
                }
        except Exception as e:
            response = {
                "success": False,
                "message": f"Login error: {str(e)}"
            }

    def handle_user_request(self):
        """Handle user access request submission"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode())
            email = data.get('email')
            full_name = data.get('full_name')
            department = data.get('department', '')
            requested_role = data.get('requested_role', 'user')
            business_justification = data.get('business_justification', '')
            manager_email = data.get('manager_email', '')

            if not email or not full_name:
                response = {
                    "success": False,
                    "message": "Email and full name are required"
                }
            else:
                response = self.demo.submit_user_request(
                    email, full_name, department, requested_role,
                    business_justification, manager_email
                )
        except Exception as e:
            response = {
                "success": False,
                "message": f"Request error: {str(e)}"
            }

        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())

    def serve_admin_panel(self):
        """Serve the admin panel for user management"""
        # This will be a large HTML content, so I'll create it as a separate method
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(self.get_admin_panel_html().encode())

    def serve_request_access_page(self):
        """Serve the user access request page"""
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(self.get_request_access_html().encode())

    def serve_bom_analytics_page(self):
        """Serve the BOM analytics page"""
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(self.get_bom_analytics_html().encode())

    def get_admin_panel_html(self):
        """Get admin panel HTML content"""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Panel - User Management</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); line-height: 1.6; }
        .navbar { background: white; border-bottom: 1px solid var(--yazaki-border); padding: 1rem 2rem; box-shadow: var(--shadow-sm); }
        .navbar-brand { display: flex; align-items: center; gap: 1rem; }
        .logo { width: 40px; height: 40px; background: var(--yazaki-red); color: white; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.25rem; }
        .navbar-title { font-size: 1.5rem; font-weight: 600; color: var(--yazaki-blue); }
        .container { max-width: 1200px; margin: 2rem auto; padding: 0 2rem; }
        .admin-header { background: white; border-radius: 12px; padding: 2rem; margin-bottom: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); }
        .admin-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .admin-subtitle { color: var(--yazaki-dark-gray); font-size: 1.125rem; }
        .admin-tabs { display: flex; gap: 1rem; margin-bottom: 2rem; }
        .tab-btn { background: white; border: 1px solid var(--yazaki-border); color: var(--yazaki-blue); padding: 0.75rem 1.5rem; border-radius: 8px; cursor: pointer; font-weight: 500; transition: all 0.3s ease; }
        .tab-btn.active { background: var(--yazaki-blue); color: white; border-color: var(--yazaki-blue); }
        .tab-btn:hover:not(.active) { background: var(--yazaki-gray); }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .card { background: white; border-radius: 12px; padding: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); margin-bottom: 2rem; }
        .card-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); margin-bottom: 1rem; }
        .table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
        .table th, .table td { padding: 0.75rem; text-align: left; border-bottom: 1px solid var(--yazaki-border); }
        .table th { background: var(--yazaki-gray); font-weight: 600; color: var(--yazaki-blue); }
        .btn { background: var(--yazaki-blue); color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; font-weight: 500; text-decoration: none; display: inline-block; transition: all 0.3s ease; font-size: 0.875rem; }
        .btn:hover { background: var(--yazaki-red); }
        .btn-success { background: #28a745; }
        .btn-success:hover { background: #218838; }
        .btn-danger { background: var(--yazaki-red); }
        .btn-danger:hover { background: #a01729; }
        .btn-secondary { background: var(--yazaki-dark-gray); }
        .btn-secondary:hover { background: #5a6268; }
        .status-badge { padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
        .status-pending { background: #fff3cd; color: #856404; }
        .status-approved { background: #d4edda; color: #155724; }
        .status-rejected { background: #f8d7da; color: #721c24; }
        .status-active { background: #d4edda; color: #155724; }
        .status-inactive { background: #f8d7da; color: #721c24; }
        .action-buttons { display: flex; gap: 0.5rem; }
        .loading { text-align: center; padding: 2rem; color: var(--yazaki-dark-gray); }
        .empty-state { text-align: center; padding: 3rem; color: var(--yazaki-dark-gray); }
        .back-link { color: var(--yazaki-blue); text-decoration: none; font-weight: 500; margin-bottom: 1rem; display: inline-block; }
        .back-link:hover { color: var(--yazaki-red); }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Admin Panel - User Management</div>
        </div>
    </nav>
    <div class="container">
        <a href="/" class="back-link">← Back to Dashboard</a>
        <div class="admin-header">
            <h1 class="admin-title">User Management System</h1>
            <p class="admin-subtitle">Manage user access requests and system users</p>
        </div>
        <div class="admin-tabs">
            <button class="tab-btn active" onclick="showTab('requests')">Pending Requests</button>
            <button class="tab-btn" onclick="showTab('users')">All Users</button>
        </div>
        <div id="requests-tab" class="tab-content active">
            <div class="card">
                <h3 class="card-title">Pending Access Requests</h3>
                <div id="requests-loading" class="loading">Loading requests...</div>
                <div id="requests-content" style="display: none;">
                    <table class="table">
                        <thead>
                            <tr><th>Name</th><th>Email</th><th>Department</th><th>Role</th><th>Request Date</th><th>Actions</th></tr>
                        </thead>
                        <tbody id="requests-tbody"></tbody>
                    </table>
                </div>
                <div id="requests-empty" class="empty-state" style="display: none;"><p>No pending requests</p></div>
            </div>
        </div>
        <div id="users-tab" class="tab-content">
            <div class="card">
                <h3 class="card-title">System Users</h3>
                <div id="users-loading" class="loading">Loading users...</div>
                <div id="users-content" style="display: none;">
                    <table class="table">
                        <thead>
                            <tr><th>Name</th><th>Email</th><th>Department</th><th>Role</th><th>Status</th><th>Created</th><th>Actions</th></tr>
                        </thead>
                        <tbody id="users-tbody"></tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    <script>
        let currentTab = 'requests';
        function showTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
            document.getElementById(tabName + '-tab').classList.add('active');
            currentTab = tabName;
            if (tabName === 'requests') loadRequests();
            else if (tabName === 'users') loadUsers();
        }
        function loadRequests() {
            document.getElementById('requests-loading').style.display = 'block';
            document.getElementById('requests-content').style.display = 'none';
            document.getElementById('requests-empty').style.display = 'none';
            fetch('/api/admin/requests').then(response => response.json()).then(requests => {
                document.getElementById('requests-loading').style.display = 'none';
                if (requests.length === 0) {
                    document.getElementById('requests-empty').style.display = 'block';
                } else {
                    document.getElementById('requests-content').style.display = 'block';
                    renderRequests(requests);
                }
            }).catch(error => {
                console.error('Error loading requests:', error);
                document.getElementById('requests-loading').innerHTML = 'Error loading requests';
            });
        }
        function renderRequests(requests) {
            const tbody = document.getElementById('requests-tbody');
            tbody.innerHTML = '';
            requests.forEach(request => {
                const row = document.createElement('tr');
                row.innerHTML = `<td>${request.full_name}</td><td>${request.email}</td><td>${request.department || 'N/A'}</td><td>${request.requested_role}</td><td>${formatDate(request.request_date)}</td><td><div class="action-buttons"><button class="btn btn-success" onclick="approveRequest(${request.id})">Approve</button><button class="btn btn-danger" onclick="rejectRequest(${request.id})">Reject</button></div></td>`;
                tbody.appendChild(row);
            });
        }
        function loadUsers() {
            document.getElementById('users-loading').style.display = 'block';
            document.getElementById('users-content').style.display = 'none';
            fetch('/api/admin/users').then(response => response.json()).then(users => {
                document.getElementById('users-loading').style.display = 'none';
                document.getElementById('users-content').style.display = 'block';
                renderUsers(users);
            }).catch(error => {
                console.error('Error loading users:', error);
                document.getElementById('users-loading').innerHTML = 'Error loading users';
            });
        }
        function renderUsers(users) {
            const tbody = document.getElementById('users-tbody');
            tbody.innerHTML = '';
            users.forEach(user => {
                const row = document.createElement('tr');
                const statusClass = user.is_active ? 'status-active' : 'status-inactive';
                const statusText = user.is_active ? 'Active' : 'Inactive';
                const actionText = user.is_active ? 'Deactivate' : 'Activate';
                const actionClass = user.is_active ? 'btn-danger' : 'btn-success';
                row.innerHTML = `<td>${user.full_name}</td><td>${user.email}</td><td>${user.department || 'N/A'}</td><td>${user.role}</td><td><span class="status-badge ${statusClass}">${statusText}</span></td><td>${formatDate(user.created_at)}</td><td><div class="action-buttons">${user.role !== 'admin' ? `<button class="btn ${actionClass}" onclick="toggleUserStatus(${user.id}, ${!user.is_active})">${actionText}</button>` : ''}<button class="btn btn-secondary" onclick="resetPassword(${user.id})">Reset Password</button></div></td>`;
                tbody.appendChild(row);
            });
        }
        function approveRequest(requestId) {
            if (confirm('Approve this user request?')) {
                const notes = prompt('Add approval notes (optional):') || '';
                fetch(`/api/admin/requests/${requestId}/approve`, {
                    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ notes })
                }).then(response => response.json()).then(result => {
                    if (result.success) {
                        alert(`User approved successfully!\\nTemporary password: ${result.temp_password}\\nEmail: ${result.email}`);
                        loadRequests();
                    } else { alert('Error: ' + result.message); }
                }).catch(error => { console.error('Error:', error); alert('Error approving request'); });
            }
        }
        function rejectRequest(requestId) {
            if (confirm('Reject this user request?')) {
                const notes = prompt('Add rejection reason:') || '';
                fetch(`/api/admin/requests/${requestId}/reject`, {
                    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ notes })
                }).then(response => response.json()).then(result => {
                    if (result.success) { alert('User request rejected'); loadRequests(); }
                    else { alert('Error: ' + result.message); }
                }).catch(error => { console.error('Error:', error); alert('Error rejecting request'); });
            }
        }
        function toggleUserStatus(userId, activate) {
            const action = activate ? 'activate' : 'deactivate';
            if (confirm(`${action.charAt(0).toUpperCase() + action.slice(1)} this user?`)) {
                fetch(`/api/admin/users/${userId}/status`, {
                    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ is_active: activate })
                }).then(response => response.json()).then(result => {
                    if (result.success) { alert(result.message); loadUsers(); }
                    else { alert('Error: ' + result.message); }
                }).catch(error => { console.error('Error:', error); alert('Error updating user status'); });
            }
        }
        function resetPassword(userId) {
            if (confirm('Reset password for this user?')) {
                fetch(`/api/admin/users/${userId}/reset-password`, { method: 'POST' })
                .then(response => response.json()).then(result => {
                    if (result.success) { alert(`Password reset successfully!\\nNew temporary password: ${result.temp_password}\\nEmail: ${result.email}`); }
                    else { alert('Error: ' + result.message); }
                }).catch(error => { console.error('Error:', error); alert('Error resetting password'); });
            }
        }
        function formatDate(dateString) {
            if (!dateString) return 'N/A';
            try {
                const date = new Date(dateString);
                return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
            } catch { return dateString; }
        }
        loadRequests();
    </script>
</body>
</html>'''

    def get_request_access_html(self):
        """Get user access request page HTML content"""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Request System Access - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --yazaki-red: #C41E3A;
            --yazaki-blue: #1B365D;
            --yazaki-gray: #F8F9FA;
            --yazaki-dark-gray: #6C757D;
            --yazaki-text: #212529;
            --yazaki-border: #DEE2E6;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
            --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: linear-gradient(135deg, var(--yazaki-blue) 0%, var(--yazaki-red) 100%); min-height: 100vh; display: flex; align-items: center; justify-content: center; }
        .request-container { background: white; border-radius: 16px; padding: 3rem; box-shadow: 0 20px 40px rgba(0,0,0,0.1); max-width: 600px; width: 100%; margin: 2rem; }
        .request-header { text-align: center; margin-bottom: 2rem; }
        .logo { width: 60px; height: 60px; background: var(--yazaki-red); color: white; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.5rem; margin: 0 auto 1rem; }
        .request-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .request-subtitle { color: var(--yazaki-dark-gray); font-size: 1.125rem; }
        .form-group { margin-bottom: 1.5rem; }
        .form-label { display: block; margin-bottom: 0.5rem; font-weight: 600; color: var(--yazaki-blue); }
        .form-input, .form-select, .form-textarea { width: 100%; padding: 0.75rem; border: 2px solid var(--yazaki-border); border-radius: 8px; font-size: 1rem; transition: all 0.3s ease; }
        .form-input:focus, .form-select:focus, .form-textarea:focus { outline: none; border-color: var(--yazaki-red); box-shadow: 0 0 0 3px rgba(196, 30, 58, 0.1); }
        .form-textarea { min-height: 100px; resize: vertical; }
        .btn { background: var(--yazaki-red); color: white; border: none; padding: 1rem 2rem; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 1rem; transition: all 0.3s ease; width: 100%; }
        .btn:hover { background: #a01729; transform: translateY(-2px); box-shadow: 0 4px 12px rgba(196, 30, 58, 0.3); }
        .btn:disabled { background: var(--yazaki-dark-gray); cursor: not-allowed; transform: none; box-shadow: none; }
        .back-link { color: var(--yazaki-blue); text-decoration: none; font-weight: 500; margin-bottom: 2rem; display: inline-block; }
        .back-link:hover { color: var(--yazaki-red); }
        .alert { padding: 1rem; border-radius: 8px; margin-bottom: 1rem; }
        .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .alert-error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .required { color: var(--yazaki-red); }
    </style>
</head>
<body>
    <div class="request-container">
        <a href="/" class="back-link">← Back to Login</a>

        <div class="request-header">
            <div class="logo">Y</div>
            <h1 class="request-title">Request System Access</h1>
            <p class="request-subtitle">Submit your access request for FlowForge ETL</p>
        </div>

        <div id="alert-container"></div>

        <form id="request-form">
            <div class="form-group">
                <label class="form-label" for="email">Email Address <span class="required">*</span></label>
                <input type="email" id="email" name="email" class="form-input" required>
            </div>

            <div class="form-group">
                <label class="form-label" for="full_name">Full Name <span class="required">*</span></label>
                <input type="text" id="full_name" name="full_name" class="form-input" required>
            </div>

            <div class="form-group">
                <label class="form-label" for="department">Department</label>
                <select id="department" name="department" class="form-select">
                    <option value="">Select Department</option>
                    <option value="Engineering">Engineering</option>
                    <option value="Manufacturing">Manufacturing</option>
                    <option value="Quality Assurance">Quality Assurance</option>
                    <option value="Supply Chain">Supply Chain</option>
                    <option value="IT">Information Technology</option>
                    <option value="Finance">Finance</option>
                    <option value="Human Resources">Human Resources</option>
                    <option value="Management">Management</option>
                    <option value="Other">Other</option>
                </select>
            </div>

            <div class="form-group">
                <label class="form-label" for="requested_role">Requested Access Level</label>
                <select id="requested_role" name="requested_role" class="form-select">
                    <option value="user">Standard User</option>
                    <option value="power_user">Power User</option>
                    <option value="analyst">Data Analyst</option>
                    <option value="manager">Manager</option>
                </select>
            </div>

            <div class="form-group">
                <label class="form-label" for="manager_email">Manager Email</label>
                <input type="email" id="manager_email" name="manager_email" class="form-input" placeholder="manager@yazaki.com">
            </div>

            <div class="form-group">
                <label class="form-label" for="business_justification">Business Justification</label>
                <textarea id="business_justification" name="business_justification" class="form-textarea"
                    placeholder="Please explain why you need access to FlowForge ETL and how you plan to use it..."></textarea>
            </div>

            <button type="submit" class="btn" id="submit-btn">Submit Access Request</button>
        </form>
    </div>

    <script>
        document.getElementById('request-form').addEventListener('submit', function(e) {
            e.preventDefault();

            const submitBtn = document.getElementById('submit-btn');
            const alertContainer = document.getElementById('alert-container');

            // Disable submit button
            submitBtn.disabled = true;
            submitBtn.textContent = 'Submitting...';

            // Clear previous alerts
            alertContainer.innerHTML = '';

            // Get form data
            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());

            // Submit request
            fetch('/api/auth/request', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(result => {
                if (result.success) {
                    alertContainer.innerHTML = `
                        <div class="alert alert-success">
                            <strong>Request Submitted Successfully!</strong><br>
                            ${result.message}<br>
                            You will receive an email notification when your request is reviewed.
                        </div>
                    `;
                    document.getElementById('request-form').reset();
                } else {
                    alertContainer.innerHTML = `
                        <div class="alert alert-error">
                            <strong>Error:</strong> ${result.message}
                        </div>
                    `;
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alertContainer.innerHTML = `
                    <div class="alert alert-error">
                        <strong>Error:</strong> Failed to submit request. Please try again.
                    </div>
                `;
            })
            .finally(() => {
                // Re-enable submit button
                submitBtn.disabled = false;
                submitBtn.textContent = 'Submit Access Request';
            });
        });
    </script>
</body>
</html>'''

    def get_bom_analytics_html(self):
        """Get BOM analytics page HTML content"""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Master BOM Analytics - Yazaki Group</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root { --yazaki-red: #C41E3A; --yazaki-blue: #1B365D; --yazaki-gray: #F8F9FA; --yazaki-dark-gray: #6C757D; --yazaki-text: #212529; --yazaki-border: #DEE2E6; --shadow-sm: 0 1px 3px rgba(0,0,0,0.12); }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--yazaki-gray); color: var(--yazaki-text); line-height: 1.6; }
        .navbar { background: white; border-bottom: 1px solid var(--yazaki-border); padding: 1rem 2rem; box-shadow: var(--shadow-sm); }
        .navbar-brand { display: flex; align-items: center; gap: 1rem; }
        .logo { width: 40px; height: 40px; background: var(--yazaki-red); color: white; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.25rem; }
        .navbar-title { font-size: 1.5rem; font-weight: 600; color: var(--yazaki-blue); }
        .container { max-width: 1400px; margin: 2rem auto; padding: 0 2rem; }
        .analytics-header { background: white; border-radius: 12px; padding: 2rem; margin-bottom: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); }
        .analytics-title { font-size: 2rem; font-weight: 700; color: var(--yazaki-blue); margin-bottom: 0.5rem; }
        .analytics-subtitle { color: var(--yazaki-dark-gray); font-size: 1.125rem; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
        .metric-card { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); text-align: center; }
        .metric-value { font-size: 2rem; font-weight: 700; color: var(--yazaki-red); margin-bottom: 0.5rem; }
        .metric-label { color: var(--yazaki-dark-gray); font-size: 0.875rem; font-weight: 500; }
        .metric-change { font-size: 0.75rem; margin-top: 0.25rem; }
        .metric-change.positive { color: #28a745; }
        .metric-change.negative { color: #dc3545; }
        .charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 2rem; margin-bottom: 2rem; }
        .chart-card { background: white; border-radius: 12px; padding: 2rem; box-shadow: var(--shadow-sm); border: 1px solid var(--yazaki-border); }
        .chart-title { font-size: 1.25rem; font-weight: 600; color: var(--yazaki-blue); margin-bottom: 1rem; }
        .chart-container { position: relative; height: 300px; }
        .chart-container.large { height: 400px; }
        .back-link { color: var(--yazaki-blue); text-decoration: none; font-weight: 500; margin-bottom: 1rem; display: inline-block; }
        .back-link:hover { color: var(--yazaki-red); }
        .loading { text-align: center; padding: 2rem; color: var(--yazaki-dark-gray); }
        .tabs { display: flex; gap: 1rem; margin-bottom: 2rem; }
        .tab-btn { background: white; border: 1px solid var(--yazaki-border); color: var(--yazaki-blue); padding: 0.75rem 1.5rem; border-radius: 8px; cursor: pointer; font-weight: 500; transition: all 0.3s ease; }
        .tab-btn.active { background: var(--yazaki-blue); color: white; border-color: var(--yazaki-blue); }
        .tab-btn:hover:not(.active) { background: var(--yazaki-gray); }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <div class="logo">Y</div>
            <div class="navbar-title">Master BOM Analytics</div>
        </div>
    </nav>

    <div class="container">
        <a href="/" class="back-link">← Back to Dashboard</a>

        <div class="analytics-header">
            <h1 class="analytics-title">Master BOM Analytics Dashboard</h1>
            <p class="analytics-subtitle">Comprehensive analysis of component data, supplier performance, and cost metrics</p>
        </div>

        <div id="loading" class="loading">Loading analytics data...</div>

        <div id="analytics-content" style="display: none;">
            <div class="metrics-grid" id="summary-metrics"></div>

            <div class="tabs">
                <button class="tab-btn active" onclick="showTab('overview')">Overview</button>
                <button class="tab-btn" onclick="showTab('suppliers')">Suppliers</button>
                <button class="tab-btn" onclick="showTab('costs')">Cost Analysis</button>
                <button class="tab-btn" onclick="showTab('quality')">Quality</button>
                <button class="tab-btn" onclick="showTab('inventory')">Inventory</button>
                <button class="tab-btn" onclick="showTab('projects')">Projects</button>
            </div>

            <div id="overview-tab" class="tab-content active">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Component Categories Distribution</h3>
                        <div class="chart-container"><canvas id="componentCategoriesChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Supplier Distribution</h3>
                        <div class="chart-container"><canvas id="supplierDistributionChart"></canvas></div>
                    </div>
                </div>
            </div>

            <div id="suppliers-tab" class="tab-content">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Supplier Quality Scores</h3>
                        <div class="chart-container"><canvas id="supplierQualityChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Supplier Market Share</h3>
                        <div class="chart-container"><canvas id="supplierMarketShareChart"></canvas></div>
                    </div>
                </div>
            </div>

            <div id="costs-tab" class="tab-content">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Monthly Cost Trends</h3>
                        <div class="chart-container large"><canvas id="monthlyCostsChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Cost Breakdown</h3>
                        <div class="chart-container"><canvas id="costBreakdownChart"></canvas></div>
                    </div>
                </div>
            </div>

            <div id="quality-tab" class="tab-content">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Defect Rate Trends</h3>
                        <div class="chart-container large"><canvas id="defectRatesChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Supplier Quality Performance</h3>
                        <div class="chart-container"><canvas id="supplierQualityPerformanceChart"></canvas></div>
                    </div>
                </div>
            </div>

            <div id="inventory-tab" class="tab-content">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Stock Level Distribution</h3>
                        <div class="chart-container"><canvas id="stockLevelsChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Inventory Turnover Rates</h3>
                        <div class="chart-container"><canvas id="turnoverRatesChart"></canvas></div>
                    </div>
                </div>
            </div>

            <div id="projects-tab" class="tab-content">
                <div class="charts-grid">
                    <div class="chart-card">
                        <h3 class="chart-title">Project Component Distribution</h3>
                        <div class="chart-container"><canvas id="projectDistributionChart"></canvas></div>
                    </div>
                    <div class="chart-card">
                        <h3 class="chart-title">Project Timeline Progress</h3>
                        <div class="chart-container large"><canvas id="timelineProgressChart"></canvas></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let analyticsData = null;
        let charts = {};

        function showTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
            document.getElementById(tabName + '-tab').classList.add('active');
            initializeTabCharts(tabName);
        }

        function initializeTabCharts(tabName) {
            if (!analyticsData) return;
            switch(tabName) {
                case 'overview':
                    if (!charts.componentCategories) {
                        charts.componentCategories = createDoughnutChart('componentCategoriesChart',
                            analyticsData.component_categories.labels, analyticsData.component_categories.data, analyticsData.component_categories.colors);
                    }
                    if (!charts.supplierDistribution) {
                        charts.supplierDistribution = createDoughnutChart('supplierDistributionChart',
                            analyticsData.supplier_distribution.labels, analyticsData.supplier_distribution.data, analyticsData.supplier_distribution.colors);
                    }
                    break;
                case 'suppliers':
                    if (!charts.supplierQuality) {
                        charts.supplierQuality = createBarChart('supplierQualityChart',
                            analyticsData.quality_metrics.supplier_quality.labels, analyticsData.quality_metrics.supplier_quality.data,
                            analyticsData.quality_metrics.supplier_quality.colors, 'Quality Score (%)');
                    }
                    if (!charts.supplierMarketShare) {
                        charts.supplierMarketShare = createPieChart('supplierMarketShareChart',
                            analyticsData.supplier_distribution.labels, analyticsData.supplier_distribution.data, analyticsData.supplier_distribution.colors);
                    }
                    break;
                case 'costs':
                    if (!charts.monthlyCosts) {
                        charts.monthlyCosts = createLineChart('monthlyCostsChart',
                            analyticsData.cost_analysis.monthly_costs.labels, analyticsData.cost_analysis.monthly_costs.datasets);
                    }
                    if (!charts.costBreakdown) {
                        charts.costBreakdown = createDoughnutChart('costBreakdownChart',
                            analyticsData.cost_analysis.cost_breakdown.labels, analyticsData.cost_analysis.cost_breakdown.data, analyticsData.cost_analysis.cost_breakdown.colors);
                    }
                    break;
                case 'quality':
                    if (!charts.defectRates) {
                        charts.defectRates = createLineChart('defectRatesChart',
                            analyticsData.quality_metrics.defect_rates.labels, analyticsData.quality_metrics.defect_rates.datasets);
                    }
                    if (!charts.supplierQualityPerformance) {
                        charts.supplierQualityPerformance = createBarChart('supplierQualityPerformanceChart',
                            analyticsData.quality_metrics.supplier_quality.labels, analyticsData.quality_metrics.supplier_quality.data,
                            analyticsData.quality_metrics.supplier_quality.colors, 'Quality Score (%)');
                    }
                    break;
                case 'inventory':
                    if (!charts.stockLevels) {
                        charts.stockLevels = createDoughnutChart('stockLevelsChart',
                            analyticsData.inventory_analysis.stock_levels.labels, analyticsData.inventory_analysis.stock_levels.data, analyticsData.inventory_analysis.stock_levels.colors);
                    }
                    if (!charts.turnoverRates) {
                        charts.turnoverRates = createLineChart('turnoverRatesChart',
                            analyticsData.inventory_analysis.turnover_rates.labels,
                            [{ label: 'Turnover Rate', data: analyticsData.inventory_analysis.turnover_rates.data,
                               borderColor: analyticsData.inventory_analysis.turnover_rates.borderColor,
                               backgroundColor: analyticsData.inventory_analysis.turnover_rates.backgroundColor }]);
                    }
                    break;
                case 'projects':
                    if (!charts.projectDistribution) {
                        charts.projectDistribution = createBarChart('projectDistributionChart',
                            analyticsData.project_analysis.project_distribution.labels, analyticsData.project_analysis.project_distribution.data,
                            analyticsData.project_analysis.project_distribution.colors, 'Components Count');
                    }
                    if (!charts.timelineProgress) {
                        charts.timelineProgress = createLineChart('timelineProgressChart',
                            analyticsData.project_analysis.timeline_progress.labels, analyticsData.project_analysis.timeline_progress.datasets);
                    }
                    break;
            }
        }

        function createDoughnutChart(canvasId, labels, data, colors) {
            const ctx = document.getElementById(canvasId).getContext('2d');
            return new Chart(ctx, {
                type: 'doughnut',
                data: { labels: labels, datasets: [{ data: data, backgroundColor: colors, borderWidth: 2, borderColor: '#fff' }] },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { padding: 20, usePointStyle: true } } } }
            });
        }

        function createPieChart(canvasId, labels, data, colors) {
            const ctx = document.getElementById(canvasId).getContext('2d');
            return new Chart(ctx, {
                type: 'pie',
                data: { labels: labels, datasets: [{ data: data, backgroundColor: colors, borderWidth: 2, borderColor: '#fff' }] },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { padding: 20, usePointStyle: true } } } }
            });
        }

        function createBarChart(canvasId, labels, data, colors, yAxisLabel) {
            const ctx = document.getElementById(canvasId).getContext('2d');
            return new Chart(ctx, {
                type: 'bar',
                data: { labels: labels, datasets: [{ data: data, backgroundColor: colors, borderWidth: 1, borderColor: colors }] },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: yAxisLabel } } } }
            });
        }

        function createLineChart(canvasId, labels, datasets) {
            const ctx = document.getElementById(canvasId).getContext('2d');
            return new Chart(ctx, {
                type: 'line',
                data: { labels: labels, datasets: datasets },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'top' } }, scales: { y: { beginAtZero: true } } }
            });
        }

        function loadAnalytics() {
            fetch('/api/bom/analytics')
                .then(response => response.json())
                .then(data => {
                    analyticsData = data;
                    document.getElementById('loading').style.display = 'none';
                    document.getElementById('analytics-content').style.display = 'block';
                    populateSummaryMetrics(data.summary_metrics);
                    initializeTabCharts('overview');
                })
                .catch(error => {
                    console.error('Error loading analytics:', error);
                    document.getElementById('loading').innerHTML = 'Error loading analytics data';
                });
        }

        function populateSummaryMetrics(metrics) {
            const container = document.getElementById('summary-metrics');
            container.innerHTML = `
                <div class="metric-card"><div class="metric-value">${metrics.total_components.toLocaleString()}</div><div class="metric-label">Total Components</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.active_suppliers}</div><div class="metric-label">Active Suppliers</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.total_projects}</div><div class="metric-label">Active Projects</div></div>
                <div class="metric-card"><div class="metric-value">$${metrics.avg_cost_per_component}</div><div class="metric-label">Avg Cost/Component</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.quality_score}%</div><div class="metric-label">Quality Score</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.inventory_turnover}</div><div class="metric-label">Inventory Turnover</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.cost_variance}%</div><div class="metric-label">Cost Variance</div><div class="metric-change ${metrics.cost_variance < 0 ? 'positive' : 'negative'}">${metrics.cost_variance < 0 ? 'Under Budget' : 'Over Budget'}</div></div>
                <div class="metric-card"><div class="metric-value">${metrics.delivery_performance}%</div><div class="metric-label">Delivery Performance</div></div>
            `;
        }

        loadAnalytics();
    </script>
</body>
</html>'''

def run_server(port=8000):
    """Run the demo server"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, FlowForgeHTTPHandler)

    print(f"FlowForge ETL Demo Server")
    print(f"Server running at: http://localhost:{port}")
    print(f"Demo credentials: admin@flowforge.com / admin123")
    print(f"API Health: http://localhost:{port}/api/health")
    print(f"Press Ctrl+C to stop the server")
    print("=" * 60)

    # Open browser automatically
    def open_browser():
        import time
        time.sleep(1)  # Wait for server to start
        webbrowser.open(f'http://localhost:{port}')

    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
