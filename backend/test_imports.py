#!/usr/bin/env python3
"""
Test script to identify import issues
"""

print("Testing imports...")

try:
    print("1. Testing app.core.settings...")
    from app.core.settings import settings
    print("✅ Settings imported successfully")
except Exception as e:
    print(f"❌ Settings import failed: {e}")

try:
    print("2. Testing app.core.database...")
    from app.core.database import engine, Base
    print("✅ Database imported successfully")
except Exception as e:
    print(f"❌ Database import failed: {e}")

try:
    print("3. Testing app.api.v1.api...")
    from app.api.v1.api import api_router
    print("✅ API router imported successfully")
except Exception as e:
    print(f"❌ API router import failed: {e}")

try:
    print("4. Testing FastAPI...")
    from fastapi import FastAPI
    print("✅ FastAPI imported successfully")
except Exception as e:
    print(f"❌ FastAPI import failed: {e}")

try:
    print("5. Testing app.main...")
    from app.main import app
    print("✅ Main app imported successfully")
except Exception as e:
    print(f"❌ Main app import failed: {e}")

print("Import test completed!")
