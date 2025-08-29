# FlowForge ETL - Quick Start Checklist ✅

Use this checklist to quickly set up the project on your laptop.

## 📋 Pre-Setup Checklist

- [ ] **Docker Desktop installed and running**
  - Download: https://www.docker.com/products/docker-desktop
  - Verify: `docker --version` works

- [ ] **Node.js 18+ installed** (for development)
  - Download: https://nodejs.org/
  - Verify: `node --version` shows 18+

- [ ] **Python 3.11+ installed** (for development)
  - Download: https://www.python.org/downloads/
  - Verify: `python --version` shows 3.11+

- [ ] **Git installed**
  - Download: https://git-scm.com/
  - Verify: `git --version` works

## 🚀 Quick Setup (5 minutes)

### Windows Users
- [ ] Open PowerShell as Administrator
- [ ] Clone the repository: `git clone <repo-url>`
- [ ] Navigate to project: `cd flowforge-etl2`
- [ ] Set execution policy: `Set-ExecutionPolicy RemoteSigned`
- [ ] Run setup: `.\scripts\setup-dev-windows.ps1`
- [ ] Start production: `.\scripts\start-prod-windows.ps1`

### macOS/Linux Users
- [ ] Open Terminal
- [ ] Clone the repository: `git clone <repo-url>`
- [ ] Navigate to project: `cd flowforge-etl2`
- [ ] Make scripts executable: `chmod +x scripts/*.sh`
- [ ] Start production: `./scripts/start-prod.sh`

## ✅ Verification

- [ ] **Frontend accessible**: http://localhost:3000
- [ ] **Backend accessible**: http://localhost:8000
- [ ] **API docs accessible**: http://localhost:8000/docs
- [ ] **Can login with**: admin@flowforge.com / admin123

## 🛠️ Development Setup (Optional)

If you need to modify code:

### Backend Development
- [ ] Navigate to backend: `cd backend`
- [ ] Create virtual environment: `python -m venv venv`
- [ ] Activate environment:
  - Windows: `.\venv\Scripts\Activate.ps1`
  - macOS/Linux: `source venv/bin/activate`
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Copy environment: `cp ../.env .env` (or `copy ..\\.env .env` on Windows)
- [ ] Run migrations: `alembic upgrade head`
- [ ] Start dev server: `uvicorn app.main:app --reload`

### Frontend Development
- [ ] Navigate to frontend: `cd frontend`
- [ ] Install dependencies: `npm install`
- [ ] Start dev server: `npm run dev`

## 🆘 Quick Fixes

### If something doesn't work:

1. **Docker issues**
   - [ ] Restart Docker Desktop
   - [ ] Run: `docker-compose down && docker-compose up --build`

2. **Port conflicts**
   - [ ] Check if ports 3000, 8000, 5432 are free
   - [ ] Kill processes using these ports

3. **Permission errors (Windows)**
   - [ ] Run PowerShell as Administrator
   - [ ] Set execution policy: `Set-ExecutionPolicy RemoteSigned`

4. **Environment issues**
   - [ ] Check `.env` file exists in project root
   - [ ] Copy from `.env.example` if missing

5. **Database issues**
   - [ ] Delete `backend/flowforge_etl.db` file
   - [ ] Run migrations again: `alembic upgrade head`

## 📞 Need Help?

1. [ ] Check `SETUP_GUIDE.md` for detailed instructions
2. [ ] Check Docker logs: `docker-compose logs -f`
3. [ ] Check service status: `docker-compose ps`
4. [ ] Contact the development team

## 🎯 Success Criteria

You're ready to go when:
- [ ] All services show as "healthy" in `docker-compose ps`
- [ ] You can access the frontend at http://localhost:3000
- [ ] You can login with the default credentials
- [ ] You can upload and process a test file

---

**Total setup time: ~5-10 minutes** ⏱️

**Need detailed help?** See `SETUP_GUIDE.md` 📖
