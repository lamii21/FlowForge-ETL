"""
FlowForge ETL System - System Tests
Test system endpoints and health checks
"""

import pytest
from httpx import AsyncClient


class TestSystemEndpoints:
    """Test system and health check endpoints"""

    async def test_health_check(self, client: AsyncClient):
        """Test basic health check endpoint"""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "FlowForge ETL System"
        assert "version" in data
        assert "timestamp" in data

    async def test_system_health(self, client: AsyncClient):
        """Test system health endpoint"""
        response = await client.get("/api/v1/system/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "FlowForge ETL System"

    async def test_detailed_health_check(self, client: AsyncClient, auth_headers: dict):
        """Test detailed health check with authentication"""
        response = await client.get(
            "/api/v1/system/health/detailed",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "unhealthy"]
        assert "checks" in data
        assert "database" in data["checks"]

    async def test_detailed_health_unauthorized(self, client: AsyncClient):
        """Test detailed health check without authentication"""
        response = await client.get("/api/v1/system/health/detailed")
        
        assert response.status_code == 401


class TestAPIDocumentation:
    """Test API documentation endpoints"""

    async def test_openapi_schema(self, client: AsyncClient):
        """Test OpenAPI schema endpoint"""
        response = await client.get("/openapi.json")
        
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert data["info"]["title"] == "FlowForge ETL System"

    async def test_docs_redirect(self, client: AsyncClient):
        """Test docs endpoint redirect"""
        # In development, docs should be available
        # In production, it might be disabled
        response = await client.get("/docs", follow_redirects=False)
        
        # Should either show docs (200) or be disabled (404)
        assert response.status_code in [200, 404]
