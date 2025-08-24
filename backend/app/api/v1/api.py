"""
FlowForge ETL System API Router
Main API router that includes all endpoint modules
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, master_bom, files, system, users

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(master_bom.router, prefix="/master-bom", tags=["master-bom"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
