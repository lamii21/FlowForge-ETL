#!/usr/bin/env python3
"""
FlowForge ETL - Minimal Backend Server
Simple HTTP server with authentication and basic APIs
"""

import json
import hashlib
import time
import os
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import webbrowser

class FlowForgeBackend:
    """Minimal backend implementation"""
    
    def __init__(self):
        # Demo users for authentication
        self.users = {
            "admin@yazaki.com": {
                "id": "admin-001",
                "email": "admin@yazaki.com",
                "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
                "name": "System Administrator",
                "role": "admin",
                "department": "IT"
            },
            "operator@yazaki.com": {
                "id": "operator-001", 
                "email": "operator@yazaki.com",
                "password_hash": hashlib.sha256("operator123".encode()).hexdigest(),
                "name": "Maria Garcia",
                "role": "operator",
                "department": "Manufacturing"
            }
        }
        
        # Demo tokens (in production, use JWT)
        self.active_tokens = {}
        
    def authenticate_user(self, email, password):
        """Authenticate user credentials"""
        user = self.users.get(email)
        if not user:
            return None
            
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user["password_hash"] != password_hash:
            return None
            
        # Create token
        token = f"token_{int(time.time())}_{email.split('@')[0]}"
        self.active_tokens[token] = {
            "user": user,
            "created_at": datetime.now().isoformat(),
            "expires_at": datetime.now().isoformat()  # In production, set real expiry
        }
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "name": user["name"],
                "role": user["role"],
                "department": user["department"]
            }
        }
    
    def get_bom_analytics(self):
        """Get BOM analytics data"""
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
    
    def get_system_metrics(self):
        """Get system metrics"""
        return {
            "processing_jobs": 12,
            "active_users": 3,
            "files_processed_today": 47,
            "system_uptime": "2d 14h 32m",
            "memory_usage": "68%",
            "cpu_usage": "23%",
            "disk_usage": "45%"
        }
    
    def get_user_activity(self):
        """Get user activity feed"""
        return [
            {
                "id": 1,
                "user": "John Smith",
                "action": "edited Wire_Harness_BOM_Q1_2024.xlsx",
                "timestamp": "2 hours ago"
            },
            {
                "id": 2,
                "user": "Maria Garcia", 
                "action": "uploaded Supplier_Database_Updated.csv",
                "timestamp": "4 hours ago"
            },
            {
                "id": 3,
                "user": "David Chen",
                "action": "shared Quality_Standards_Report.pdf with the team",
                "timestamp": "1 day ago"
            }
        ]

class FlowForgeHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler"""
    
    def __init__(self, *args, **kwargs):
        self.backend = FlowForgeBackend()
        super().__init__(*args, **kwargs)
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == "/api/health":
            self.send_json_response({
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "version": "1.0.0"
            })
        elif path == "/api/bom/analytics":
            analytics = self.backend.get_bom_analytics()
            self.send_json_response(analytics)
        elif path == "/api/v1/system/metrics":
            metrics = self.backend.get_system_metrics()
            self.send_json_response(metrics)
        elif path == "/api/v1/system/activity":
            activity = self.backend.get_user_activity()
            self.send_json_response(activity)
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == "/api/v1/auth/login":
            self.handle_login()
        elif path == "/api/v1/auth/logout":
            self.handle_logout()
        elif path == "/api/v1/auth/request-access":
            self.handle_access_request()
        else:
            self.send_error(404, "Not Found")
    
    def handle_login(self):
        """Handle login request"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                self.send_json_response({
                    "detail": "Email and password required"
                }, status_code=400)
                return
            
            auth_result = self.backend.authenticate_user(email, password)
            
            if auth_result:
                self.send_json_response(auth_result)
            else:
                self.send_json_response({
                    "detail": "Incorrect email or password"
                }, status_code=401)
                
        except Exception as e:
            self.send_json_response({
                "detail": f"Login error: {str(e)}"
            }, status_code=500)

    def handle_logout(self):
        """Handle logout request"""
        try:
            # In a real system, we'd invalidate the token
            self.send_json_response({
                "message": "Logged out successfully"
            })
        except Exception as e:
            self.send_json_response({
                "detail": f"Logout error: {str(e)}"
            }, status_code=500)
    
    def handle_access_request(self):
        """Handle access request submission"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))

            # Validate required fields
            required_fields = ['name', 'email', 'password', 'reason']
            for field in required_fields:
                if field not in request_data or not request_data[field]:
                    self.send_json_response({
                        'success': False,
                        'message': f'Missing required field: {field}'
                    }, 400)
                    return

            # Create access request
            access_request = {
                'id': str(int(time.time() * 1000)),
                'name': request_data['name'],
                'email': request_data['email'],
                'password': request_data['password'],  # In real app, this would be hashed
                'reason': request_data['reason'],
                'status': 'pending',
                'requestedAt': datetime.now().isoformat(),
                'reviewedAt': None,
                'reviewedBy': None
            }

            # In a real application, this would be saved to a database
            # For demo purposes, we'll just return success

            self.send_json_response({
                'success': True,
                'message': 'Access request submitted successfully! You will be notified when approved.',
                'requestId': access_request['id']
            })

        except json.JSONDecodeError:
            self.send_json_response({
                'success': False,
                'message': 'Invalid JSON data'
            }, 400)
        except Exception as e:
            self.send_json_response({
                'success': False,
                'message': f'Server error: {str(e)}'
            }, 500)

    def send_json_response(self, data, status_code=200):
        """Send JSON response with CORS headers"""
        response = json.dumps(data, default=str)
        self.send_response(status_code)
        self.send_cors_headers()
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(response.encode())
    
    def send_cors_headers(self):
        """Send CORS headers"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
    
    def log_message(self, format, *args):
        """Override to reduce log noise"""
        pass

def run_server():
    """Run the minimal backend server"""
    print('🚀 Starting FlowForge Minimal Backend...')
    
    # Use Heroku's PORT environment variable or default to 8000
    port = int(os.environ.get('PORT', 8000))
    server_address = ('0.0.0.0', port)  # Listen on all interfaces for cloud deployment
    httpd = HTTPServer(server_address, FlowForgeHTTPHandler)
    
    print(f'🌐 Backend API running at: http://0.0.0.0:{port}')
    print(f'🔐 Login endpoint: http://0.0.0.0:{port}/api/v1/auth/login')
    print(f'📊 Analytics endpoint: http://0.0.0.0:{port}/api/bom/analytics')
    print(f'⚙️  Health check: http://0.0.0.0:{port}/api/health')
    print('Press Ctrl+C to stop the server')
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n🛑 Server stopped by user')
        httpd.server_close()

if __name__ == "__main__":
    run_server()
