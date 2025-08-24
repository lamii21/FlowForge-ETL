#!/usr/bin/env python3
"""
Simple test script to verify FlowForge ETL setup
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test basic imports"""
    try:
        print("Testing FastAPI import...")
        import fastapi
        print(f"✅ FastAPI {fastapi.__version__} imported successfully")
        
        print("Testing Uvicorn import...")
        import uvicorn
        print(f"✅ Uvicorn imported successfully")
        
        print("Testing SQLAlchemy import...")
        import sqlalchemy
        print(f"✅ SQLAlchemy {sqlalchemy.__version__} imported successfully")
        
        print("Testing Pydantic import...")
        import pydantic
        print(f"✅ Pydantic {pydantic.VERSION} imported successfully")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_basic_app():
    """Test basic FastAPI app creation"""
    try:
        from fastapi import FastAPI
        
        app = FastAPI(title="Test App")
        
        @app.get("/")
        def read_root():
            return {"message": "Hello FlowForge!"}
        
        print("✅ Basic FastAPI app created successfully")
        return True
    except Exception as e:
        print(f"❌ App creation error: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 FlowForge ETL System - Basic Setup Test")
    print("=" * 50)
    
    # Test imports
    if not test_imports():
        print("❌ Import tests failed")
        return False
    
    print()
    
    # Test basic app
    if not test_basic_app():
        print("❌ App creation tests failed")
        return False
    
    print()
    print("✅ All basic tests passed!")
    print("🚀 Ready to start FlowForge ETL System")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
