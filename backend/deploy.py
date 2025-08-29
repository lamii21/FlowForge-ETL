#!/usr/bin/env python3
"""
FlowForge ETL - Local Deployment Script
Quick setup and launch for development and testing
"""

import os
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def start_minimal_server():
    """Start the minimal backend server"""
    print("🚀 Starting FlowForge ETL Server...")
    try:
        # Start the minimal backend
        subprocess.Popen([sys.executable, "minimal_backend.py"])
        time.sleep(2)  # Give server time to start
        print("✅ Server started on http://localhost:8000")
        return True
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False

def open_application():
    """Open the application in browser"""
    print("🌐 Opening FlowForge ETL in browser...")
    try:
        # Open the homepage file directly
        homepage_path = Path("yazaki_homepage.html").absolute()
        webbrowser.open(f"file:///{homepage_path}")
        print("✅ Application opened in browser")
        return True
    except Exception as e:
        print(f"❌ Failed to open browser: {e}")
        return False

def main():
    """Main deployment function"""
    print("🔧 FlowForge ETL - Deployment Script")
    print("=" * 50)
    
    # Change to backend directory
    backend_dir = Path(__file__).parent
    os.chdir(backend_dir)
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Start server
    if not start_minimal_server():
        return False
    
    # Open application
    if not open_application():
        return False
    
    print("\n🎉 FlowForge ETL deployed successfully!")
    print("📋 Access Information:")
    print("   🏠 Homepage: Open from browser (automatically opened)")
    print("   🔐 Login: Click 'Login' button on homepage")
    print("   👨‍💼 Admin: admin@yazaki.com / admin123")
    print("   👩‍🔧 Operator: operator@yazaki.com / operator123")
    print("   🔧 Backend API: http://localhost:8000/api/health")
    print("\n⚠️  Keep this terminal open to maintain the server")
    print("   Press Ctrl+C to stop the server")
    
    try:
        # Keep script running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Deployment stopped by user")
        return True

if __name__ == "__main__":
    main()
