#!/usr/bin/env python3
"""
FlowForge ETL Server Starter
Simple script to start the FlowForge ETL server
"""

import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    """Start the FlowForge ETL server"""
    print("🚀 Starting FlowForge ETL System with FastAPI...")
    
    try:
        # Import and run the FastAPI server
        import uvicorn
        from app.main import app
        
        # Run the FastAPI application
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            reload=True
        )
    except ImportError as e:
        print(f"❌ Import error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
