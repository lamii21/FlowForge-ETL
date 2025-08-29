# FlowForge ETL System - Start Frontend Development Server (Windows)

Write-Host "⚛️ Starting FlowForge ETL Frontend Development Server..." -ForegroundColor Green

# Check if we're in the right directory
if (-not (Test-Path "frontend")) {
    Write-Host "❌ Error: frontend directory not found. Please run this script from the project root." -ForegroundColor Red
    exit 1
}

# Check if node_modules exists
if (-not (Test-Path "frontend/node_modules")) {
    Write-Host "❌ Error: node_modules not found." -ForegroundColor Red
    Write-Host "Please run setup-dev-windows.ps1 first to install dependencies." -ForegroundColor Yellow
    exit 1
}

# Change to frontend directory
Set-Location "frontend"

# Check if .env file exists for frontend environment variables
if (-not (Test-Path ".env")) {
    Write-Host "Creating frontend .env file..." -ForegroundColor Yellow
    @"
# Frontend Environment Variables
VITE_API_URL=http://localhost:8000/api/v1
"@ | Out-File -FilePath ".env" -Encoding UTF8
    Write-Host "✅ Frontend .env file created" -ForegroundColor Green
}

# Start the development server
Write-Host "`n🚀 Starting Vite development server..." -ForegroundColor Green
Write-Host "Frontend will be available at: http://localhost:3000" -ForegroundColor Cyan
Write-Host "Make sure the backend is running at: http://localhost:8000" -ForegroundColor Yellow
Write-Host "`nPress Ctrl+C to stop the server`n" -ForegroundColor Yellow

try {
    npm run dev
}
catch {
    Write-Host "`n❌ Server stopped" -ForegroundColor Red
}
finally {
    # Return to project root
    Set-Location ".."
}
