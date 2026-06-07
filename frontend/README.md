# Birla Frontend

React frontend for the Birla CCTV Analytics dashboard.

## Structure

```
frontend/
├── src/
│   ├── components/       # Reusable UI components
│   │   ├── Layout.tsx    # Main layout with sidebar
│   │   └── Sidebar.tsx   # Navigation sidebar
│   ├── pages/            # Page components
│   │   ├── Dashboard.tsx # Overview dashboard
│   │   └── ModulePage.tsx # Generic module page (reusable for all modules)
│   ├── services/         # API services
│   │   └── api.ts        # Backend API communication
│   ├── App.tsx           # Main app with routing
│   ├── index.css         # Global styles
│   └── main.tsx          # Entry point
└── package.json
```

## Features

- **Dashboard**: Overview of all 5 CCTV analytics modules
- **Sidebar Navigation**: Quick access to all modules
- **Module Pages**: View events and cameras for each analytics type:
  - Helmet Detection
  - Fire & Smoke
  - Intrusion
  - Speed Detection
  - Violence Detection

## Prerequisites

- Node.js 20.x or higher
- Backend running on `http://127.0.0.1:8000`

## Run Development Server

```powershell
cd "d:\ML Projects\demo\birla\frontend"
npm run dev
```

## Build for Production

```powershell
cd "d:\ML Projects\demo\birla\frontend"
npm run build
```

The built files will be in the `dist/` folder.

## API Integration

The frontend connects to the backend gateway at `http://127.0.0.1:8000` and uses these endpoints:

- `GET /health` - Backend health check
- `GET /api/modules` - List all modules with status
- `GET /api/modules/folders` - Module folder diagnostics
- `GET /api/<module>/health` - Module health (helmet, fire-smoke, intrusion, speed, violence)
- `GET /api/<module>/events` - Module events
- `GET /api/<module>/cameras` - Module cameras
