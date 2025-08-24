#!/usr/bin/env python3
"""
FlowForge ETL - Production Server
Clean server startup without demo conflicts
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
import time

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
    """FlowForge ETL Demo Implementation"""
    
    def __init__(self):
        self.db_path = "flowforge_demo.db"
        self.storage_path = "storage/documents"
        self.etl_output_path = "storage/etl_processed"
        self.init_database()
        self.init_storage()
        self.init_etl()
        
        # Create default admin user and sample data
        self.create_default_user()
        self.create_sample_libraries()
        self.create_sample_documents()
    
    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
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

        conn.commit()
        conn.close()

    def init_storage(self):
        """Initialize file storage directories"""
        os.makedirs(self.storage_path, exist_ok=True)
        os.makedirs(self.etl_output_path, exist_ok=True)
        for i in range(1, 7):  # Create directories for 6 libraries
            os.makedirs(os.path.join(self.storage_path, str(i)), exist_ok=True)
        print(f"✅ Storage initialized: {self.storage_path}")
        print(f"✅ ETL output directory: {self.etl_output_path}")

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

            (3, 2, "Component_Data_Batch_01.csv", "Component Data Batch 01",
             "Batch processing data for component enrichment", "2/batch_01.csv",
             1258291, "text/csv", "published", 1, 0, "processing,batch,data", 1),

            (4, 3, "Quality_Analysis_Q1_2024.pdf", "Quality Analysis Q1 2024",
             "Comprehensive quality analysis report", "3/quality_analysis.pdf",
             2936832, "application/pdf", "published", 1, 0, "quality,analysis,report", 5)
        ]

        for doc_data in documents:
            cursor.execute('''
                INSERT OR REPLACE INTO documents
                (id, library_id, name, title, description, file_path, file_size, content_type,
                 status, version_major, version_minor, tags, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', doc_data)

        conn.commit()
        conn.close()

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

    def get_bom_analytics(self):
        """Get comprehensive BOM analytics data"""
        return {
            "component_categories": {
                "labels": ["Connectors", "Wire Harnesses", "Terminals", "Housings", "Relays", "Fuses", "Sensors"],
                "data": [1247, 856, 2134, 678, 234, 189, 156],
                "colors": ["#C41E3A", "#1B365D", "#28a745", "#ffc107", "#17a2b8", "#6f42c1", "#fd7e14"]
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


class FlowForgeHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler for FlowForge"""
    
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
        elif path == "/api/etl/status":
            self.handle_etl_status()
        elif path == "/api/etl/test":
            self.handle_etl_test()
        elif path == "/dashboard":
            self.serve_dashboard_page()
        elif path == "/api/libraries":
            libraries = self.demo.get_libraries()
            self.send_json_response(libraries)
        elif path == "/api/bom/analytics":
            analytics = self.demo.get_bom_analytics()
            self.send_json_response(analytics)
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == "/api/etl/quick-process":
            self.handle_etl_quick_process()
        else:
            self.send_error(404, "Not Found")
    
    def serve_homepage(self):
        """Serve the beautiful Yazaki Group homepage"""
        try:
            # Try to serve the new beautiful homepage
            with open('yazaki_homepage.html', 'r', encoding='utf-8') as f:
                html_content = f.read()
        except FileNotFoundError:
            # Fallback to simple homepage
            html_content = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FlowForge ETL - Yazaki Group</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .header { text-align: center; margin-bottom: 40px; }
        .logo { font-size: 2.5rem; font-weight: bold; color: #C41E3A; margin-bottom: 10px; }
        .subtitle { font-size: 1.2rem; color: #1B365D; }
        .features { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin: 40px 0; }
        .feature { background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #C41E3A; }
        .feature h3 { color: #1B365D; margin-bottom: 10px; }
        .cta { text-align: center; margin-top: 40px; }
        .btn { display: inline-block; padding: 12px 24px; background: #C41E3A; color: white; text-decoration: none; border-radius: 5px; margin: 0 10px; }
        .btn:hover { background: #A01729; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 40px 0; }
        .stat { text-align: center; padding: 20px; background: #1B365D; color: white; border-radius: 8px; }
        .stat-number { font-size: 2rem; font-weight: bold; }
        .stat-label { font-size: 0.9rem; opacity: 0.9; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo">YAZAKI GROUP</div>
            <div class="logo" style="font-size: 2rem; margin-top: 10px;">FlowForge ETL</div>
            <div class="subtitle">Manufacturing Intelligence Platform</div>
        </div>
        
        <div class="stats">
            <div class="stat">
                <div class="stat-number">5,494</div>
                <div class="stat-label">Components Processed</div>
            </div>
            <div class="stat">
                <div class="stat-number">23</div>
                <div class="stat-label">Active Suppliers</div>
            </div>
            <div class="stat">
                <div class="stat-number">98.2%</div>
                <div class="stat-label">Quality Score</div>
            </div>
            <div class="stat">
                <div class="stat-number">0.39s</div>
                <div class="stat-label">Processing Time</div>
            </div>
        </div>
        
        <div class="features">
            <div class="feature">
                <h3>🔄 Advanced ETL Processing</h3>
                <p>Complete Extract-Transform-Load pipeline with multi-format support, data validation, and quality reporting.</p>
            </div>
            <div class="feature">
                <h3>📊 Real-time Analytics</h3>
                <p>Comprehensive BOM analytics with supplier performance, cost analysis, and quality metrics.</p>
            </div>
            <div class="feature">
                <h3>🔗 Master BOM Integration</h3>
                <p>Seamless integration with master datasets for data enrichment and validation.</p>
            </div>
            <div class="feature">
                <h3>📁 Document Management</h3>
                <p>Professional document library system with version control and collaboration features.</p>
            </div>
        </div>
        
        <div class="cta">
            <a href="/dashboard" class="btn">Launch Dashboard</a>
            <a href="/api/etl/status" class="btn">ETL Status</a>
            <a href="/api/etl/test" class="btn">Test ETL</a>
        </div>
    </div>
</body>
</html>'''
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html_content.encode())

    def serve_health_check(self):
        """Serve health check"""
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "etl_available": ETL_AVAILABLE,
            "version": "1.0.0"
        }
        self.send_json_response(health_data)

    def serve_dashboard_page(self):
        """Serve dashboard page"""
        html_content = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FlowForge ETL Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1400px; margin: 0 auto; }
        .header { background: #1B365D; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .dashboard-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h3 { color: #1B365D; margin-bottom: 15px; }
        .btn { display: inline-block; padding: 10px 20px; background: #C41E3A; color: white; text-decoration: none; border-radius: 4px; margin: 5px; }
        .btn:hover { background: #A01729; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>FlowForge ETL Dashboard</h1>
            <p>Manufacturing Intelligence Platform - Yazaki Group</p>
        </div>
        
        <div class="dashboard-grid">
            <div class="card">
                <h3>🔄 ETL Operations</h3>
                <p>Process and transform manufacturing data</p>
                <a href="/api/etl/test" class="btn">Test ETL</a>
                <a href="/api/etl/status" class="btn">Status</a>
            </div>
            
            <div class="card">
                <h3>📊 BOM Analytics</h3>
                <p>Comprehensive bill of materials analysis</p>
                <a href="/api/bom/analytics" class="btn">View Analytics</a>
            </div>
            
            <div class="card">
                <h3>📁 Document Libraries</h3>
                <p>Manage and organize documents</p>
                <a href="/api/libraries" class="btn">View Libraries</a>
            </div>
            
            <div class="card">
                <h3>⚙️ System Health</h3>
                <p>Monitor system status and performance</p>
                <a href="/api/health" class="btn">Health Check</a>
            </div>
        </div>
    </div>
</body>
</html>'''
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html_content.encode())

    def handle_etl_status(self):
        """Handle ETL status endpoint"""
        try:
            status = {
                "etl_available": ETL_AVAILABLE,
                "processor_initialized": self.demo.etl_processor is not None,
                "output_directory": self.demo.etl_output_path,
                "supported_formats": ["CSV", "Excel", "JSON"] if ETL_AVAILABLE else [],
                "pandas_version": pd.__version__ if ETL_AVAILABLE else None
            }
            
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
                'Part_Number': ['YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-CONN-001'],
                'Description': ['Connector A', 'Wire B', 'Terminal C', 'Connector A'],
                'Quantity': [10, 20, 15, 10],
                'Price': [1.50, 0.75, 2.25, 1.50]
            }
            
            # Create temporary file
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
            # Create sample data for processing
            sample_data = {
                'Part_Number': ['YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-RELAY-004', 'YZ-FUSE-005'],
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


def run_server():
    """Run the FlowForge ETL server"""
    print('🚀 Starting FlowForge ETL Server...')
    
    # Create server
    server_address = ('localhost', 8000)
    httpd = HTTPServer(server_address, FlowForgeHTTPHandler)
    
    print(f'🌐 FlowForge ETL Server running at: http://localhost:8000')
    print(f'📊 Dashboard available at: http://localhost:8000/dashboard')
    print(f'🏠 Homepage: http://localhost:8000')
    print(f'⚙️  ETL Status: http://localhost:8000/api/etl/status')
    print(f'🧪 ETL Test: http://localhost:8000/api/etl/test')
    print('Press Ctrl+C to stop the server')
    
    # Auto-open browser after a short delay
    def open_browser():
        time.sleep(2)
        try:
            webbrowser.open('http://localhost:8000')
            print('🌐 Opened homepage in browser')
        except:
            pass
    
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n🛑 Server stopped by user')
        httpd.server_close()


if __name__ == "__main__":
    run_server()
