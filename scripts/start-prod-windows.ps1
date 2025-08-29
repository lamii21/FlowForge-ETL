# FlowForge ETL System - Production Startup Script (Windows)

param(
    [switch]$Build,
    [switch]$Stop,
    [switch]$Logs,
    [switch]$Status,
    [switch]$Help
)

if ($Help) {
    Write-Host @"
FlowForge ETL System - Production Deployment (Windows)

Usage: .\start-prod-windows.ps1 [options]

Options:
  -Build     Force rebuild of Docker images
  -Stop      Stop all services
  -Logs      Show service logs
  -Status    Show service status
  -Help      Show this help message

"@
    exit 0
}

Write-Host "🚀 FlowForge ETL System - Production Deployment" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green

# Function to check if Docker is running
function Test-DockerRunning {
    try {
        docker info | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

# Check if Docker is installed and running
Write-Host "Checking Docker..." -NoNewline
if (-not (Get-Command "docker" -ErrorAction SilentlyContinue)) {
    Write-Host " ❌ Docker not found" -ForegroundColor Red
    Write-Host "Please install Docker Desktop from: https://www.docker.com/products/docker-desktop" -ForegroundColor Cyan
    exit 1
}

if (-not (Test-DockerRunning)) {
    Write-Host " ❌ Docker is not running" -ForegroundColor Red
    Write-Host "Please start Docker Desktop and try again." -ForegroundColor Yellow
    exit 1
}

Write-Host " ✅ Docker is running" -ForegroundColor Green

# Handle different operations
if ($Stop) {
    Write-Host "`n🛑 Stopping all services..." -ForegroundColor Yellow
    docker-compose down
    Write-Host "✅ All services stopped" -ForegroundColor Green
    exit 0
}

if ($Logs) {
    Write-Host "`n📋 Showing service logs..." -ForegroundColor Yellow
    docker-compose logs -f
    exit 0
}

if ($Status) {
    Write-Host "`n📊 Service Status:" -ForegroundColor Yellow
    docker-compose ps
    exit 0
}

# Check for environment variables
Write-Host "`n🔍 Checking environment configuration..." -ForegroundColor Yellow

if (-not (Test-Path ".env")) {
    Write-Host "⚠️ Warning: .env file not found!" -ForegroundColor Yellow
    Write-Host "Creating production .env from template..." -ForegroundColor Yellow
    
    if (Test-Path ".env.production.template") {
        Copy-Item ".env.production.template" ".env"
        Write-Host "❌ IMPORTANT: Please edit .env file with your production values!" -ForegroundColor Red
        Write-Host "Especially change SECRET_KEY and database passwords!" -ForegroundColor Red
        Write-Host "Press any key to continue after editing .env file..."
        $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    }
    else {
        Write-Host "❌ Error: .env.production.template not found" -ForegroundColor Red
        exit 1
    }
}

# Check for critical environment variables
$envContent = Get-Content ".env" -Raw
if ($envContent -match "CHANGE_THIS") {
    Write-Host "❌ Error: Please update all CHANGE_THIS values in .env file!" -ForegroundColor Red
    Write-Host "Critical security settings need to be configured." -ForegroundColor Yellow
    exit 1
}

# Stop existing containers
Write-Host "`n🛑 Stopping existing containers..." -ForegroundColor Yellow
docker-compose down

# Build and start services
if ($Build) {
    Write-Host "`n🔨 Building and starting services (with rebuild)..." -ForegroundColor Yellow
    docker-compose up --build -d
}
else {
    Write-Host "`n🔨 Starting services..." -ForegroundColor Yellow
    docker-compose up -d
}

# Wait for services to be ready
Write-Host "`n⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Check service health
Write-Host "`n🔍 Checking service health..." -ForegroundColor Yellow
docker-compose ps

# Run database migrations
Write-Host "`n🗄️ Running database migrations..." -ForegroundColor Yellow
try {
    docker-compose exec backend alembic upgrade head
    Write-Host "✅ Database migrations completed" -ForegroundColor Green
}
catch {
    Write-Host "⚠️ Warning: Database migration failed" -ForegroundColor Yellow
}

# Create default admin user
Write-Host "`n👤 Setting up default admin user..." -ForegroundColor Yellow
$createAdminScript = @"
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
"@

try {
    $createAdminScript | docker-compose exec -T backend python -c -
}
catch {
    Write-Host "⚠️ Warning: Could not create admin user" -ForegroundColor Yellow
}

Write-Host "`n✅ Production environment is ready!" -ForegroundColor Green
Write-Host @"

📊 Services:
  - Frontend: http://localhost:3000
  - Backend API: http://localhost:8000
  - API Documentation: http://localhost:8000/docs

🔐 Default Login:
  - Email: admin@flowforge.com
  - Password: admin123

📝 Useful commands:
  - View logs: .\scripts\start-prod-windows.ps1 -Logs
  - Stop services: .\scripts\start-prod-windows.ps1 -Stop
  - View status: .\scripts\start-prod-windows.ps1 -Status
  - Rebuild: .\scripts\start-prod-windows.ps1 -Build

"@ -ForegroundColor Cyan
