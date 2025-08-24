# FlowForge ETL - React Frontend

A modern, creative React-based frontend for FlowForge ETL, designed for manufacturing environments with a focus on professional UI/UX and enterprise-grade functionality.

## 🚀 Features

### Modern Design System
- **Creative UI/UX**: Professional design with Yazaki Group branding
- **Responsive Layout**: Mobile-first design that works on all devices
- **Dark/Light Themes**: Customizable theme system
- **Micro-interactions**: Smooth animations and transitions using Framer Motion

### Component Architecture
- **TypeScript**: Full type safety and better developer experience
- **Ant Design**: Enterprise-class UI components
- **React Router**: Client-side routing with protected routes
- **React Query**: Efficient data fetching and caching
- **Zustand**: Lightweight state management

### Key Pages & Features
- **Dashboard**: Interactive metrics and quick actions
- **Master BOM**: Component specification management
- **BOM Analytics**: Interactive charts and data visualization
- **Document Library**: SharePoint-like document management
- **File Processing**: Data enrichment workflows
- **User Management**: Role-based access control

## 🛠️ Technology Stack

### Core Technologies
- **React 18**: Latest React with concurrent features
- **TypeScript**: Type-safe development
- **Vite**: Fast build tool and development server
- **Tailwind CSS**: Utility-first CSS framework

### UI & Design
- **Ant Design**: Enterprise UI component library
- **Framer Motion**: Animation library for React
- **Lucide React**: Beautiful icon library
- **Chart.js**: Interactive data visualization
- **React Hot Toast**: Modern notification system

### Data & State Management
- **Axios**: HTTP client for API calls
- **React Query**: Server state management
- **Zustand**: Client state management
- **React Hook Form**: Form handling and validation

## 📦 Installation & Setup

### Prerequisites
- Node.js 16+ and npm/yarn
- Backend server running on http://localhost:8000

### Install Dependencies
```bash
cd frontend
npm install
# or
yarn install
```

### Development Server
```bash
npm run dev
# or
yarn dev
```

The frontend will be available at `http://localhost:5173`

### Build for Production
```bash
npm run build
# or
yarn build
```

## 🎨 Design System

### Color Palette
- **Primary Red**: #C41E3A (Yazaki Red)
- **Primary Blue**: #1B365D (Yazaki Blue)
- **Success**: #28a745
- **Warning**: #ffc107
- **Error**: #dc3545
- **Gray Scale**: #f8f9fa, #e9ecef, #6c757d, #212529

### Typography
- **Font Family**: Inter (Google Fonts)
- **Weights**: 300, 400, 500, 600, 700, 800
- **Responsive**: Fluid typography scales

### Components
- **Cards**: Rounded corners, subtle shadows, hover effects
- **Buttons**: Gradient backgrounds, smooth transitions
- **Forms**: Clean inputs with focus states
- **Navigation**: Modern sidebar with animations

## 🏗️ Project Structure

```
frontend/
├── public/                 # Static assets
├── src/
│   ├── components/        # Reusable components
│   │   ├── Layout.tsx     # Main layout wrapper
│   │   └── ProtectedRoute.tsx
│   ├── contexts/          # React contexts
│   │   └── AuthContext.tsx
│   ├── pages/            # Page components
│   │   ├── Dashboard.tsx
│   │   ├── Login.tsx
│   │   ├── MasterBOM.tsx
│   │   ├── BOMAnalytics.tsx
│   │   ├── DocumentLibrary.tsx
│   │   ├── FileProcessing.tsx
│   │   └── Users.tsx
│   ├── hooks/            # Custom React hooks
│   ├── utils/            # Utility functions
│   ├── types/            # TypeScript type definitions
│   ├── App.tsx           # Main app component
│   ├── App.css           # Global styles
│   └── main.tsx          # App entry point
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.js
```

## 🔐 Authentication & Security

### Protected Routes
- All main application routes require authentication
- Role-based access control for admin features
- Automatic redirect to login for unauthenticated users

### User Roles
- **Admin**: Full system access including user management
- **Manager**: Access to analytics and reporting
- **Operator**: Standard BOM and processing access
- **Viewer**: Read-only access to documents

## 📱 Responsive Design

### Breakpoints
- **Mobile**: < 576px
- **Tablet**: 576px - 768px
- **Desktop**: 768px - 1200px
- **Large Desktop**: > 1200px

### Mobile Features
- Collapsible sidebar navigation
- Touch-friendly interactions
- Optimized layouts for small screens
- Swipe gestures for navigation

## 🎯 Performance Optimizations

### Code Splitting
- Route-based code splitting
- Lazy loading of heavy components
- Dynamic imports for charts and visualizations

### Caching Strategy
- React Query for server state caching
- Service worker for offline functionality
- Optimized bundle sizes with Vite

### Accessibility
- WCAG 2.1 AA compliance
- Keyboard navigation support
- Screen reader compatibility
- High contrast mode support

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the frontend directory:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_TITLE=FlowForge ETL
VITE_APP_VERSION=2.0.0
```

### Proxy Configuration
The development server is configured to proxy API requests to the backend:

```json
{
  "proxy": "http://localhost:8000"
}
```

## 🚀 Deployment

### Production Build
```bash
npm run build
```

### Serve Static Files
The built files in `dist/` can be served by any static file server or integrated with the backend server.

### Docker Deployment
```dockerfile
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 🤝 Contributing

1. Follow the existing code style and conventions
2. Use TypeScript for all new components
3. Add proper error handling and loading states
4. Include responsive design considerations
5. Test on multiple browsers and devices

## 📄 License

This project is part of FlowForge ETL for Yazaki Group manufacturing operations.
