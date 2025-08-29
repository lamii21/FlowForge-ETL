# FlowForge ETL System - Windows Development Setup Script
# This script sets up the development environment on Windows

param(
    [switch]$SkipDocker,
    [switch]$SkipNode,
    [switch]$SkipPython,
    [switch]$Help
)

if ($Help) {
    Write-Host @"
FlowForge ETL System - Windows Development Setup

Usage: .\setup-dev-windows.ps1 [options]

Options:
  -SkipDocker    Skip Docker installation check
  -SkipNode      Skip Node.js installation check  
  -SkipPython    Skip Python installation check
  -Help          Show this help message

This script will:
1. Check for required software (Docker, Node.js, Python)
2. Install backend Python dependencies
3. Install frontend Node.js dependencies
4. Set up the database
5. Create necessary directories
6. Start the development servers

"@
    exit 0
}

Write-Host "🚀 FlowForge ETL System - Windows Development Setup" -ForegroundColor Green
Write-Host "=================================================" -ForegroundColor Green

# Function to check if a command exists
function Test-Command {
    param($Command)
    try {
        Get-Command $Command -ErrorAction Stop | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

# Function to check version
function Get-Version {
    param($Command, $VersionArg = "--version")
    try {
        $output = & $Command $VersionArg 2>&1
        return $output
    }
    catch {
        return "Not found"
    }
}

# Check prerequisites
Write-Host "`n📋 Checking Prerequisites..." -ForegroundColor Yellow

# Check Docker
if (-not $SkipDocker) {
    Write-Host "Checking Docker..." -NoNewline
    if (Test-Command "docker") {
        $dockerVersion = Get-Version "docker"
        Write-Host " ✅ Found: $($dockerVersion[0])" -ForegroundColor Green
        
        # Check if Docker is running
        try {
            docker info | Out-Null
            Write-Host "Docker is running ✅" -ForegroundColor Green
        }
        catch {
            Write-Host "⚠️ Docker is installed but not running. Please start Docker Desktop." -ForegroundColor Yellow
            Write-Host "Download from: https://www.docker.com/products/docker-desktop" -ForegroundColor Cyan
        }
    }
    else {
        Write-Host " ❌ Docker not found" -ForegroundColor Red
        Write-Host "Please install Docker Desktop from: https://www.docker.com/products/docker-desktop" -ForegroundColor Cyan
    }
}

# Check Node.js
if (-not $SkipNode) {
    Write-Host "Checking Node.js..." -NoNewline
    if (Test-Command "node") {
        $nodeVersion = Get-Version "node"
        Write-Host " ✅ Found: $nodeVersion" -ForegroundColor Green
        
        # Check npm
        if (Test-Command "npm") {
            $npmVersion = Get-Version "npm"
            Write-Host "npm version: $npmVersion" -ForegroundColor Green
        }
    }
    else {
        Write-Host " ❌ Node.js not found" -ForegroundColor Red
        Write-Host "Please install Node.js 18+ from: https://nodejs.org/" -ForegroundColor Cyan
    }
}

# Check Python
if (-not $SkipPython) {
    Write-Host "Checking Python..." -NoNewline
    if (Test-Command "python") {
        $pythonVersion = Get-Version "python"
        Write-Host " ✅ Found: $pythonVersion" -ForegroundColor Green
        
        # Check pip
        if (Test-Command "pip") {
            $pipVersion = Get-Version "pip"
            Write-Host "pip version: $pipVersion" -ForegroundColor Green
        }
    }
    else {
        Write-Host " ❌ Python not found" -ForegroundColor Red
        Write-Host "Please install Python 3.11+ from: https://www.python.org/downloads/" -ForegroundColor Cyan
    }
}

# Create directories
Write-Host "`n📁 Creating directories..." -ForegroundColor Yellow
$directories = @("backend/uploads", "backend/uploads/master_boms", "backend/uploads/processing", "backend/uploads/results")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "Created: $dir" -ForegroundColor Green
    }
    else {
        Write-Host "Exists: $dir" -ForegroundColor Gray
    }
}

# Setup backend
Write-Host "`n🐍 Setting up Python backend..." -ForegroundColor Yellow
if (Test-Path "backend") {
    Set-Location "backend"
    
    # Create virtual environment
    if (-not (Test-Path "venv")) {
        Write-Host "Creating Python virtual environment..."
        python -m venv venv
    }
    
    # Activate virtual environment
    Write-Host "Activating virtual environment..."
    & ".\venv\Scripts\Activate.ps1"
    
    # Install dependencies
    Write-Host "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    
    # Run database migrations
    Write-Host "Setting up database..."
    alembic upgrade head
    
    Set-Location ".."
    Write-Host "Backend setup complete ✅" -ForegroundColor Green
}

# Setup frontend
Write-Host "`n⚛️ Setting up React frontend..." -ForegroundColor Yellow
if (Test-Path "frontend") {
    Set-Location "frontend"
    
    # Install dependencies
    Write-Host "Installing Node.js dependencies..."
    npm install
    
    Set-Location ".."
    Write-Host "Frontend setup complete ✅" -ForegroundColor Green
}

Write-Host "`n🎉 Setup Complete!" -ForegroundColor Green
Write-Host @"

Next steps:
1. Start the development servers:
   - Backend: .\scripts\start-backend-dev.ps1
   - Frontend: .\scripts\start-frontend-dev.ps1
   
2. Or use Docker Compose:
   - docker-compose -f docker-compose.dev.yml up

3. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

4. Default login:
   - Email: admin@flowforge.com
   - Password: admin123

"@ -ForegroundColor Cyan
