# FlowForge ETL - Installation Requirements

## 🚨 Current System Status

Based on the analysis of your system, here's what needs to be installed:

### ❌ Missing Software
- **Docker Desktop** - Not installed
- **Node.js** - Not installed  
- **Python** - Not properly configured (Windows Store stub detected)

### ✅ What's Working
- **Git** - Available
- **Project Files** - All present and fixed
- **HTML Demo** - Working (opened in browser)

## 🔧 Required Installations

### 1. Install Python 3.11+
**Download:** https://www.python.org/downloads/windows/

**Important Installation Steps:**
1. Download Python 3.11 or newer
2. ✅ **CHECK "Add Python to PATH"** during installation
3. ✅ **CHECK "Install for all users"** 
4. Choose "Customize installation"
5. ✅ **CHECK "pip"** and **"py launcher"**
6. ✅ **CHECK "Add Python to environment variables"**

**Verify Installation:**
```powershell
python --version
pip --version
```

### 2. Install Node.js 18+
**Download:** https://nodejs.org/en/download/

**Installation Steps:**
1. Download LTS version (18.x or newer)
2. Run installer with default settings
3. ✅ **CHECK "Automatically install necessary tools"**

**Verify Installation:**
```powershell
node --version
npm --version
```

### 3. Install Docker Desktop
**Download:** https://www.docker.com/products/docker-desktop/

**Installation Steps:**
1. Download Docker Desktop for Windows
2. Run installer
3. Enable WSL 2 if prompted
4. Restart computer if required
5. Start Docker Desktop

**Verify Installation:**
```powershell
docker --version
docker-compose --version
```

## 🚀 Quick Start After Installation

### Option 1: Docker (Recommended)
```powershell
# Navigate to project
cd c:\Users\bouch\OneDrive\Bureau\flowforge-etl2

# Start with Docker
.\scripts\start-prod-windows.ps1
```

### Option 2: Development Setup
```powershell
# Set execution policy
Set-ExecutionPolicy RemoteSigned

# Run setup script
.\scripts\setup-dev-windows.ps1

# Start backend
.\scripts\start-backend-dev.ps1

# In another terminal, start frontend
.\scripts\start-frontend-dev.ps1
```

## 🎯 Access Points

After successful installation:
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs
- **Login:** admin@flowforge.com / admin123

## 🐛 Troubleshooting

### Python Issues
```powershell
# If Python command not found:
# 1. Reinstall Python with "Add to PATH" checked
# 2. Or use full path: C:\Python311\python.exe

# If pip not found:
python -m ensurepip --upgrade
```

### Node.js Issues
```powershell
# If node command not found:
# 1. Restart PowerShell/Command Prompt
# 2. Check PATH environment variable
# 3. Reinstall Node.js
```

### Docker Issues
```powershell
# If Docker not starting:
# 1. Enable Hyper-V in Windows Features
# 2. Enable WSL 2
# 3. Restart computer
# 4. Start Docker Desktop manually
```

### PowerShell Execution Policy
```powershell
# If scripts won't run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## 📞 Next Steps

1. **Install the required software** (Python, Node.js, Docker)
2. **Restart your computer** to ensure PATH variables are loaded
3. **Open a new PowerShell window** as Administrator
4. **Navigate to the project directory**
5. **Run the setup script:** `.\scripts\setup-dev-windows.ps1`

## 🎉 Demo Available Now

While you install the requirements, you can view the **working HTML demo** that's already open in your browser showing:
- Dashboard interface
- Document management
- BOM analytics
- User management
- Processing workflows

The demo shows exactly what the full system will look like once properly installed!

---

**Estimated installation time:** 15-30 minutes
**Total setup time after installation:** 5-10 minutes
