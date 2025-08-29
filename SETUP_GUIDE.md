# FlowForge ETL System - Complete Setup Guide

This guide will help you set up the FlowForge ETL System on your laptop, whether you're using Windows, macOS, or Linux.

## 📋 Prerequisites

Before starting, ensure you have the following installed:

### Required Software

1. **Docker Desktop** (Recommended for easiest setup)
   - Windows: [Download Docker Desktop](https://www.docker.com/products/docker-desktop)
   - macOS: [Download Docker Desktop](https://www.docker.com/products/docker-desktop)
   - Linux: [Install Docker Engine](https://docs.docker.com/engine/install/)

2. **Node.js 18+** (For frontend development)
   - [Download from nodejs.org](https://nodejs.org/)
   - Verify: `node --version` and `npm --version`

3. **Python 3.11+** (For backend development)
   - Windows: [Download from python.org](https://www.python.org/downloads/)
   - macOS: `brew install python@3.11` or from python.org
   - Linux: `sudo apt install python3.11 python3.11-venv python3-pip`
   - Verify: `python --version` and `pip --version`

4. **Git** (For version control)
   - [Download from git-scm.com](https://git-scm.com/)

### Optional but Recommended

- **Redis** (For caching and background tasks)
  - Windows: [Download from GitHub](https://github.com/microsoftarchive/redis/releases)
  - macOS: `brew install redis`
  - Linux: `sudo apt install redis-server`

## 🚀 Quick Start (Docker - Recommended)

This is the fastest way to get the system running:

### Windows Users

1. **Clone the repository**
   ```powershell
   git clone <repository-url>
   cd flowforge-etl2
   ```

2. **Run the setup script**
   ```powershell
   # Set execution policy if needed
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   
   # Run setup
   .\scripts\setup-dev-windows.ps1
   ```

3. **Start with Docker**
   ```powershell
   .\scripts\start-prod-windows.ps1
   ```

### macOS/Linux Users

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd flowforge-etl2
   ```

2. **Make scripts executable**
   ```bash
   chmod +x scripts/*.sh
   ```

3. **Start with Docker**
   ```bash
   ./scripts/start-prod.sh
   ```

### Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### Default Login
- **Email**: admin@flowforge.com
- **Password**: admin123

## 🛠️ Development Setup (Manual)

For development work, you might want to run the backend and frontend separately:

### Backend Setup

#### Windows
```powershell
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment file
copy ..\\.env .env

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### macOS/Linux
```bash
# Navigate to backend
cd backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment file
cp ../.env .env

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## 🔧 Configuration

### Environment Variables

The system uses environment variables for configuration. Key files:

- **`.env`** - Development configuration (created automatically)
- **`.env.example`** - Template with all available options
- **`.env.production.template`** - Production template

### Important Settings

1. **Database Configuration**
   - Development: Uses SQLite (no setup required)
   - Production: Uses PostgreSQL (configured in Docker)

2. **Security Settings**
   - Change `SECRET_KEY` for production
   - Update `CORS_ORIGINS` for your domain

3. **File Upload Settings**
   - `MAX_FILE_SIZE`: Maximum upload size (default: 100MB)
   - `ALLOWED_FILE_EXTENSIONS`: Allowed file types

## 🧪 Testing

### Run Backend Tests
```bash
# Windows
.\scripts\start-backend-dev.ps1
cd backend
.\venv\Scripts\Activate.ps1
pytest

# macOS/Linux
cd backend
source venv/bin/activate
pytest
```

### Run Frontend Tests
```bash
cd frontend
npm run test
```

## 🐛 Troubleshooting

### Issues When Moving Project Between Laptops

1. **Missing environment files**
   - Copy `.env.example` to `.env`
   - Update configuration for your environment

2. **Absolute paths in configuration**
   - Check for hardcoded paths in config files
   - Use relative paths or environment variables

3. **Different operating systems**
   - Use provided PowerShell scripts for Windows
   - Use bash scripts for macOS/Linux

4. **Docker volumes and data**
   - Old Docker volumes may not exist
   - Run `docker-compose down -v` to clean up
   - Restart with `docker-compose up --build`

5. **Node modules platform differences**
   - Delete `frontend/node_modules`
   - Run `npm install` to reinstall for current platform

6. **Python virtual environment**
   - Delete `backend/venv` folder
   - Recreate with `python -m venv venv`

### Common Issues

1. **Docker not running**
   - Start Docker Desktop
   - Verify with: `docker info`

2. **Port conflicts**
   - Backend (8000): Change in docker-compose.yml
   - Frontend (3000): Change in docker-compose.yml
   - Database (5432): Change in docker-compose.yml

3. **Permission errors (Windows)**
   - Run PowerShell as Administrator
   - Set execution policy: `Set-ExecutionPolicy RemoteSigned`

4. **Python virtual environment issues**
   - Delete `venv` folder and recreate
   - Ensure Python 3.11+ is installed

5. **Node.js dependency issues**
   - Delete `node_modules` and `package-lock.json`
   - Run `npm install` again

6. **Database migration errors**
   - Delete database file: `backend/flowforge_etl.db`
   - Run migrations again: `alembic upgrade head`

### Getting Help

1. Check the logs:
   ```bash
   # Docker logs
   docker-compose logs -f
   
   # Individual service logs
   docker-compose logs backend
   docker-compose logs frontend
   ```

2. Verify service status:
   ```bash
   docker-compose ps
   ```

3. Reset everything:
   ```bash
   # Stop all services
   docker-compose down
   
   # Remove volumes (WARNING: This deletes data)
   docker-compose down -v
   
   # Rebuild and start
   docker-compose up --build
   ```

## 📁 Project Structure

```
flowforge-etl2/
├── backend/                 # Python FastAPI backend
│   ├── app/                # Application code
│   ├── alembic/            # Database migrations
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile         # Backend Docker config
├── frontend/               # React TypeScript frontend
│   ├── src/               # Source code
│   ├── package.json       # Node.js dependencies
│   └── Dockerfile         # Frontend Docker config
├── scripts/               # Setup and utility scripts
├── docs/                  # Documentation
├── docker-compose.yml     # Production Docker config
├── docker-compose.dev.yml # Development Docker config
├── .env                   # Environment variables
└── SETUP_GUIDE.md        # This file
```

## 🔄 Next Steps

1. **Customize the application** for your organization's needs
2. **Set up production environment** with proper security settings
3. **Configure backup strategies** for your data
4. **Set up monitoring and logging** for production use
5. **Train users** on the system functionality

## 📞 Support

If you encounter issues not covered in this guide:

1. Check the existing documentation in the `docs/` folder
2. Review the troubleshooting section above
3. Check Docker and application logs
4. Contact the development team

---

**Happy coding! 🚀**
