# 🚀 FlowForge ETL - Intelligent BOM Analysis Platform

**Enterprise-grade Excel and CSV component enrichment system for manufacturing intelligence.**

## ✨ Features

- 🔍 **Intelligent BOM Analysis** - Advanced component matching and enrichment
- 👥 **User Management** - Role-based access control (Admin/Operator)
- 📊 **Real-time Analytics** - Live dashboards and performance metrics
- 📁 **Document Management** - SharePoint integration ready
- 🔒 **Enterprise Security** - JWT authentication with secure sessions
- 📈 **Data Visualization** - Interactive charts and reporting
- 🌐 **Cloud Ready** - Deploy to Heroku, Railway, DigitalOcean

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Modern web browser

### Installation
```bash
# Clone repository
git clone https://github.com/lamii21/FlowForge-ETL.git
cd FlowForge-ETL

# Install dependencies
pip install -r requirements.txt

# Start application
python deploy.py
```

### Manual Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Start backend server
python minimal_backend.py

# Open browser to: file:///path/to/yazaki_homepage.html
```

## 👥 User Accounts

### Administrator
- **Email**: admin@yazaki.com
- **Password**: admin123
- **Access**: Full system administration

### Operator
- **Email**: operator@yazaki.com
- **Password**: operator123
- **Access**: BOM analysis and processing

## 🏗️ Architecture

### Core Components
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Backend**: Python HTTP Server with FastAPI support
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: JWT tokens with role-based access

## 📁 Project Structure

```
FlowForge-ETL/
├── 🏠 yazaki_homepage.html     # Landing page
├── 🔐 auth.html                # Authentication
├── 👨‍💼 admin.html               # Admin dashboard
├── 👩‍🔧 complete_bom_system.html # Operator interface
├── 🐍 minimal_backend.py       # Backend server
├── 🚀 deploy.py               # Deployment script
├── 📦 requirements.txt        # Dependencies
├── 🔧 Procfile                # Heroku config
├── js/api-client.js           # API client
└── app/                       # FastAPI structure
    ├── api/                   # API endpoints
    ├── core/                  # Configuration
    ├── models/                # Database models
    └── services/              # Business logic
```

## 🌐 Cloud Deployment

### Heroku
```bash
# Create Heroku app
heroku create your-app-name

# Deploy
git push heroku main
```

### Railway
1. Connect GitHub repository at https://railway.app/
2. Auto-deployment from main branch

### DigitalOcean
1. Create app from GitHub repository
2. Configure Python environment
3. Deploy

## 🔧 Configuration

### Environment Variables
```bash
PORT=8000                    # Server port
ENVIRONMENT=production       # Environment
DEBUG=false                 # Debug mode
SECRET_KEY=your-secret-key  # JWT secret
```

### Production Deployment
```bash
# FastAPI production server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 🔒 Security

- JWT authentication with role-based access
- Secure password hashing (bcrypt)
- Input validation and sanitization
- CORS protection
- File upload restrictions

## 📊 Monitoring

- **Health Check**: `/api/health`
- **System Metrics**: Real-time dashboards
- **Activity Logs**: User action tracking

## 🛠️ Development

### Adding Features
1. **Frontend**: Modify HTML files and `js/api-client.js`
2. **Backend**: Add endpoints in `app/api/`
3. **Database**: Create models in `app/models/`

### API Endpoints
- `GET /api/health` - Server health
- `POST /api/v1/auth/login` - User authentication
- `GET /api/v1/system/metrics` - System metrics
- `GET /api/bom/analytics` - BOM analytics

## 📄 License

Enterprise Software - Yazaki Group Manufacturing Intelligence Platform
