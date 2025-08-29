# FlowForge ETL System - Start Backend Development Server (Windows)

Write-Host "🐍 Starting FlowForge ETL Backend Development Server..." -ForegroundColor Green

# Check if we're in the right directory
if (-not (Test-Path "backend")) {
    Write-Host "❌ Error: backend directory not found. Please run this script from the project root." -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path "backend/venv")) {
    Write-Host "❌ Error: Python virtual environment not found." -ForegroundColor Red
    Write-Host "Please run setup-dev-windows.ps1 first to set up the environment." -ForegroundColor Yellow
    exit 1
}

# Change to backend directory
Set-Location "backend"

# Activate virtual environment
Write-Host "Activating Python virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Check if .env file exists
if (-not (Test-Path ".env")) {
    Write-Host "⚠️ Warning: .env file not found in backend directory." -ForegroundColor Yellow
    Write-Host "Copying from project root..." -ForegroundColor Yellow
    if (Test-Path "../.env") {
        Copy-Item "../.env" ".env"
        Write-Host "✅ .env file copied" -ForegroundColor Green
    }
    else {
        Write-Host "❌ No .env file found. Please create one from .env.example" -ForegroundColor Red
        exit 1
    }
}

# Create uploads directory if it doesn't exist
if (-not (Test-Path "uploads")) {
    New-Item -ItemType Directory -Path "uploads" -Force | Out-Null
    Write-Host "Created uploads directory" -ForegroundColor Green
}

# Run database migrations
Write-Host "Running database migrations..." -ForegroundColor Yellow
try {
    alembic upgrade head
    Write-Host "✅ Database migrations completed" -ForegroundColor Green
}
catch {
    Write-Host "⚠️ Warning: Database migration failed. This might be normal for first run." -ForegroundColor Yellow
}

# Start the development server
Write-Host "`n🚀 Starting FastAPI development server..." -ForegroundColor Green
Write-Host "Backend will be available at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "`nPress Ctrl+C to stop the server`n" -ForegroundColor Yellow

try {
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}
catch {
    Write-Host "`n❌ Server stopped" -ForegroundColor Red
}
finally {
    # Return to project root
    Set-Location ".."
}
