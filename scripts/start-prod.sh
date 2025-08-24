#!/bin/bash

# FlowForge ETL System - Production Startup Script

echo "🚀 Starting FlowForge ETL System in Production Mode..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check for required environment variables
if [ -z "$SECRET_KEY" ]; then
    echo "⚠️ WARNING: SECRET_KEY environment variable is not set!"
    echo "Please set a secure secret key for production."
fi

# Stop any existing containers
echo "🛑 Stopping existing containers..."
docker-compose down

# Build and start production containers
echo "🔨 Building and starting production containers..."
docker-compose up --build -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 15

# Check service health
echo "🔍 Checking service health..."
docker-compose ps

# Run database migrations
echo "🗄️ Running database migrations..."
docker-compose exec backend alembic upgrade head

# Create default admin user if it doesn't exist
echo "👤 Setting up default admin user..."
docker-compose exec backend python -c "
from app.core.database import AsyncSessionLocal
from app.services.user_service import UserService
from app.schemas.user import UserCreate
from app.models.user import UserRole
import asyncio

async def create_admin():
    async with AsyncSessionLocal() as db:
        try:
            admin_data = UserCreate(
                email='admin@flowforge.com',
                password='admin123',
                full_name='System Administrator',
                role=UserRole.ADMIN
            )
            await UserService.create_user(db, admin_data)
            print('✅ Default admin user created: admin@flowforge.com / admin123')
        except Exception as e:
            print(f'ℹ️ Admin user may already exist: {e}')

asyncio.run(create_admin())
"

echo "✅ Production environment is ready!"
echo ""
echo "📊 Services:"
echo "  - Frontend: http://localhost:3000"
echo "  - Backend API: http://localhost:8000"
echo "  - API Documentation: http://localhost:8000/docs"
echo ""
echo "🔐 Default Login:"
echo "  - Email: admin@flowforge.com"
echo "  - Password: admin123"
echo ""
echo "📝 Useful commands:"
echo "  - View logs: docker-compose logs -f"
echo "  - Stop services: docker-compose down"
echo "  - View service status: docker-compose ps"
