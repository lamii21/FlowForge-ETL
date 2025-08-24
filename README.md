# FlowForge ETL

Enterprise-grade Excel and CSV component enrichment system for manufacturing organizations like Yazaki Group. Built with Python backend and modern React TypeScript frontend.

## 🚀 Features

- **Master BOM Management**: Upload and manage Excel BOMs with versioning
- **VLOOKUP-Style Enrichment**: Automated part number matching and data enrichment
- **Role-Based Access Control**: Admin, Operator, and Viewer roles
- **Real-Time Processing**: Background job processing with progress tracking
- **Audit Trail**: Comprehensive logging for compliance and monitoring
- **Modern UI**: React + Ant Design + Tailwind CSS interface
- **Scalable Architecture**: FastAPI + PostgreSQL + Redis stack

## 🚀 Quick Start

### Docker Compose (Recommended)

1. **Clone and start**:
   `ash
   git clone <repository-url>
   cd flowforge-etl
   chmod +x scripts/start-prod.sh
   ./scripts/start-prod.sh
   `

2. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

3. **Default login**:
   - Email: admin@flowforge.com
   - Password: admin123

## 🛠️ Development

### Backend
`ash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
`

### Frontend
`ash
cd frontend
npm install
npm run dev
`

## 🧪 Testing

`ash
# Backend tests
./scripts/run-tests.sh

# Frontend tests
cd frontend && npm run test
`

## 🚀 Deployment

### Render.com
1. Fork repository
2. Connect to Render
3. Use render.yaml blueprint
4. Configure environment variables

### Manual
`ash
cp deployment/.env.production.template .env
# Edit .env with production values
docker-compose up --build -d
`

## 📊 Usage

1. **Upload Master BOM**: Excel file with part numbers and projects
2. **Process Files**: Upload files for enrichment
3. **Download Results**: Get enriched data with match statistics

## 🔧 Key Technologies

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, Redis
- **Frontend**: React, TypeScript, Ant Design, Tailwind CSS
- **Deployment**: Docker, Docker Compose, Render.com
- **Testing**: Pytest, Jest, React Testing Library

## 📄 License

MIT License - see LICENSE file for details.
