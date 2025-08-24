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
    print("🚀 Starting FlowForge ETL Server...")
    
    try:
        # Import and run the server
        from simple_app import run_server
        run_server()
    except ImportError as e:
        print(f"❌ Import error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
