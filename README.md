# Birla CCTV Analytics Platform

A comprehensive, multi-module CCTV video analytics system that provides real-time detection and monitoring capabilities for various security scenarios.

## 🎯 Overview

Birla is an enterprise-grade CCTV analytics platform designed to integrate multiple computer vision models for intelligent video surveillance. It consists of a Python FastAPI backend gateway and a modern React TypeScript frontend, unified under a single dashboard interface.

### Core Analytics Modules

1. **Helmet Detection** - Detects safety helmet usage in workplace environments
2. **Fire & Smoke Detection** - Identifies fire and smoke incidents in real-time
3. **Intrusion Detection** - Detects unauthorized access and intrusion events
4. **Speed Detection** - Monitors vehicle speed and traffic violations
5. **Violence Detection** - Detects violent activities and crowd violence incidents

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React/TypeScript)               │
│              Vite Development Server (Port 5173)             │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP/REST
                             ↓
┌─────────────────────────────────────────────────────────────┐
│              Backend Gateway (FastAPI/Uvicorn)               │
│                    Port 8000                                 │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Routes for 5 Analytics Modules                         │ │
│  │  - Health checks & module status                        │ │
│  │  - Event streams                                        │ │
│  │  - Camera management                                    │ │
│  │  - Snapshot retrieval                                   │ │
│  └────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP Proxying
        ┌────────────────────┼────────────────────┐
        ↓                    ↓                    ↓
    Port 8101            Port 8102            Port 8103
    Helmet Svc           Fire/Smoke Svc       Intrusion Svc
        │                    │                    │
        ├────────────────────┼────────────────────┤
        │                    │
        ↓                    ↓
    Port 8104            Port 8105
    Speed Svc            Violence Svc
```

## 📋 Project Structure

```
birla/
├── README.md                           # This file
├── backend/                            # FastAPI Gateway
│   ├── README.md
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                     # FastAPI application entrypoint
│   │   ├── routes/                     # Module-specific route handlers
│   │   │   ├── helmet.py
│   │   │   ├── fire_smoke.py
│   │   │   ├── intrusion.py
│   │   │   ├── speed.py
│   │   │   └── violence.py
│   │   ├── clients/                    # HTTP proxy clients
│   │   ├── schemas/                    # Pydantic response models
│   │   ├── services/                   # Business logic
│   │   │   └── folder_inspector.py    # Local folder diagnostics
│   │   └── config/                     # Configuration management
│   │       └── settings.py             # Module ports & folder mappings
│   └── ai_venv/                        # Python virtual environment
│
├── frontend/                           # React TypeScript Dashboard
│   ├── README.md
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── src/
│   │   ├── App.tsx                     # Main app with routing
│   │   ├── main.tsx                    # Entry point
│   │   ├── index.css                   # Global styles
│   │   ├── components/                 # Reusable UI components
│   │   │   ├── Layout.tsx
│   │   │   └── Sidebar.tsx
│   │   ├── pages/                      # Page components
│   │   │   ├── Dashboard.tsx           # Overview dashboard
│   │   │   └── ModulePage.tsx          # Generic module detail page
│   │   └── services/                   # API communication layer
│   │       └── api.ts
│   └── public/                         # Static assets
│
├── HELMET-192.168.1.13/                # Helmet Detection Module
│   ├── main.py
│   ├── test.py
│   ├── roi.py
│   ├── roi/
│   │   └── roi.json
│   └── MODEL/
│       └── best.pt                     # YOLOv8 model
│
├── FIRE-SMOKE-192.168.1.46/            # Fire & Smoke Detection Module
│   ├── main.py
│   ├── test.py
│   ├── info.txt
│   ├── fire_snapshots/
│   └── model/
│       └── best.pt                     # YOLOv8 model
│
├── INTRUSION-10.147.31.239/            # Intrusion Detection Module
│   ├── main.py
│   ├── test.py
│   ├── test1.py
│   ├── roi.json
│   ├── roi.py
│   ├── yolov8n.pt                      # YOLOv8 Nano model
│   └── intrusion_snapshots/
│
├── SPEED-10.147.31.229/                # Speed Detection Module
│   ├── main.py
│   ├── WORKSPACE.json
│   └── best.pt                         # YOLOv8 model
│
└── VIOLENCE-10.147.31.175/             # Violence Detection Module
    ├── test.py
    ├── crowd_roi.json
    ├── crowd_roi.py
    ├── crowd_violence.py               # Crowd violence stream
    ├── roi.py
    ├── model.py
    ├── settings.yaml
    ├── yolov8n.pt
    └── info.txt
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 20.x+**
- **GPU with CUDA support** (for optimal ML performance, CPU-only also supported)
- **4GB+ RAM** (8GB+ recommended)

### Backend Setup

1. **Navigate to backend directory:**
   ```powershell
   cd backend
   ```

2. **Create and activate virtual environment:**
   ```powershell
   python -m venv ai_venv
   .\ai_venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Run the backend server:**
   ```powershell
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

   The backend will be available at `http://127.0.0.1:8000`

### Frontend Setup

1. **In a new terminal, navigate to frontend directory:**
   ```powershell
   cd frontend
   ```

2. **Install dependencies:**
   ```powershell
   npm install
   ```

3. **Start development server:**
   ```powershell
   npm run dev
   ```

   The frontend will be available at `http://127.0.0.1:5173`

### Analytics Modules Setup

Each analytics module runs as an independent HTTP service. To start all modules:

1. **Helmet Detection** (Port 8101)
   ```powershell
   cd HELMET-192.168.1.13
   python main.py
   ```

2. **Fire & Smoke Detection** (Port 8102)
   ```powershell
   cd FIRE-SMOKE-192.168.1.46
   python main.py
   ```

3. **Intrusion Detection** (Port 8103)
   ```powershell
   cd INTRUSION-10.147.31.239
   python main.py
   ```

4. **Speed Detection** (Port 8104)
   ```powershell
   cd SPEED-10.147.31.229
   python main.py
   ```

5. **Violence Detection** (Port 8105)
   ```powershell
   cd VIOLENCE-10.147.31.175
   python test.py
   ```

## 📡 API Documentation

### Health & Status Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Backend health check |
| `GET` | `/api/modules` | List all modules with status and diagnostics |
| `GET` | `/api/modules/folders` | Filesystem diagnostics for all analytics folders |

### Module Management Endpoints

For each module, the following endpoints are available:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/{module}/health` | Module-specific health and diagnostics |
| `GET` | `/api/{module}/events` | List recent events detected by the module |
| `GET` | `/api/{module}/cameras` | Get available cameras for the module |

**Modules:** `helmet`, `fire-smoke`, `intrusion`, `speed`, `violence`

### Snapshot Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/snapshots/{module}/snapshots` | List all snapshots for a module |
| `GET` | `/api/snapshots/{module}/snapshots/{filename}` | Get a specific snapshot image |
| `GET` | `/api/snapshots/{module}/snapshots-latest` | Get the most recent snapshot |
| `GET` | `/api/snapshots/violence/crowd-snapshots` | List crowd violence snapshots |
| `GET` | `/api/snapshots/violence/crowd-snapshots-latest` | Get latest crowd violence snapshot |

### Example API Calls

```bash
# Check backend health
curl http://127.0.0.1:8000/health

# Get all modules status
curl http://127.0.0.1:8000/api/modules

# Get helmet detection events
curl http://127.0.0.1:8000/api/helmet/events

# Get latest fire/smoke snapshot
curl http://127.0.0.1:8000/api/snapshots/fire-smoke/snapshots-latest
```

## 🔧 Configuration

### Backend Configuration

Edit `backend/app/config/settings.py` to modify:

- **Module Service Ports** - Change if modules run on different ports
- **Module Folder Paths** - Update paths to analytics module directories
- **CORS Settings** - Configure cross-origin requests
- **API Response Models** - Customize response schemas

### Module Port Mapping

By default, modules are configured to run on:

| Module | Port |
|--------|------|
| Helmet Detection | 8101 |
| Fire & Smoke | 8102 |
| Intrusion | 8103 |
| Speed Detection | 8104 |
| Violence | 8105 |

If your modules run on different ports, update the configuration in `backend/app/config/settings.py`.

### Frontend Configuration

Edit environment variables in `.env` or directly in `frontend/src/services/api.ts` to change the backend API URL:

```typescript
const API_BASE = 'http://127.0.0.1:8000';
```

## 📊 Features

### Dashboard
- **Real-time Module Overview** - Status of all 5 analytics modules
- **Unified Event Stream** - View events from all modules
- **Performance Metrics** - System health and diagnostics

### Module Pages
- **Event Listings** - View all detected events with timestamps
- **Camera Management** - Monitor connected cameras
- **Snapshot Gallery** - Recent captured snapshots from each module
- **Module Health** - Folder status and model diagnostics

### Backend Features
- **HTTP Proxy Clients** - Seamless module communication
- **Folder Diagnostics** - Automatic validation of analytics folders
- **Error Handling** - Graceful fallbacks for module failures
- **RESTful API** - Standard HTTP/REST interface

## 🛠️ Development

### Backend Development

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The `--reload` flag enables auto-restart on code changes.

### Frontend Development

```powershell
cd frontend
npm install
npm run dev
```

Access the dev server with hot module replacement at `http://127.0.0.1:5173`

### Code Organization

**Backend:**
- `routes/` - HTTP endpoint handlers
- `clients/` - Module service communication
- `schemas/` - API request/response models
- `services/` - Business logic and utilities
- `config/` - Environment and module configuration

**Frontend:**
- `components/` - Reusable React components
- `pages/` - Full-page components and views
- `services/` - API communication and utilities
- `assets/` - Images, fonts, and static files

## 📦 Building for Production

### Backend

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend

```powershell
cd frontend
npm run build
npm run preview
```

The optimized build will be in `frontend/dist/` for deployment.

## 🔍 Troubleshooting

### Backend Issues

**Module service not responding:**
- Ensure each analytics module is running on the correct port
- Check firewall settings allowing localhost communication
- Verify module services by accessing their health endpoints directly:
  ```bash
  curl http://127.0.0.1:8101/health  # Helmet
  curl http://127.0.0.1:8102/health  # Fire/Smoke
  curl http://127.0.0.1:8103/health  # Intrusion
  curl http://127.0.0.1:8104/health  # Speed
  curl http://127.0.0.1:8105/health  # Violence
  ```

**Folder diagnostics missing:**
- Check that analytics folders exist in the configured paths
- Verify folder permissions
- Ensure model files (`.pt`) are present in each folder

### Frontend Issues

**Cannot connect to backend:**
- Verify backend is running on `http://127.0.0.1:8000`
- Check browser console for CORS errors
- Update API URL in `src/services/api.ts` if needed

**Module pages not loading:**
- Check network tab in browser DevTools
- Verify backend API endpoints are responding
- Look for error responses in backend console

## 📝 Dependencies

### Backend
- **FastAPI 0.115.2** - Web framework
- **Uvicorn 0.30.6** - ASGI server
- **Pydantic 2.9.2** - Data validation
- **httpx 0.27.2** - HTTP client for proxying

### Frontend
- **React 19.2.4** - UI library
- **React Router 7.13.2** - Routing
- **Vite 5.4.21** - Build tool
- **TypeScript 5.9.3** - Language
- **Sharp 0.34.5** - Image processing

### Analytics Modules
- **YOLOv8** - Object detection models
- **OpenCV** - Computer vision library
- **NumPy/SciPy** - Scientific computing
- **PyTorch** - Deep learning framework

## 🔐 Security Considerations

- **CORS Configuration** - Only allow trusted frontend origins
- **API Authentication** - Consider adding JWT or API keys for production
- **HTTPS** - Use HTTPS in production deployments
- **Sensitive Data** - Protect camera streams and event data
- **Model Files** - Keep ML models secure and backed up

## 📈 Performance Optimization

- **GPU Acceleration** - Utilize NVIDIA CUDA for faster inference
- **Batch Processing** - Process multiple frames efficiently
- **Caching** - Cache snapshots and event data
- **Load Balancing** - Deploy multiple backend instances
- **CDN** - Serve frontend assets from a CDN in production

## 🤝 Contributing

When modifying the project:

1. **Backend Changes** - Update `backend/requirements.txt` with new dependencies
2. **Frontend Changes** - Keep TypeScript types strict (`tsconfig.json`)
3. **Module Updates** - Test module integration with the gateway
4. **Documentation** - Update relevant README files

## 📞 Support & Maintenance

For issues or questions:

1. Check individual module README files
2. Review backend `app/config/settings.py` for configuration issues
3. Verify all services are running on configured ports
4. Check browser console and backend logs for error messages

## 📄 License

[Include your license information here]

## 🏢 Organization

**Birla CCTV Analytics Platform** - Enterprise Video Surveillance & Analytics

---

**Last Updated:** June 7, 2026

For detailed information about specific modules, see:
- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)
