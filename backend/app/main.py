from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import MODULES
from app.routes import fire_smoke, helmet, intrusion, speed, violence
from app.routes.snapshots import router as snapshots_router
from app.services.api_formatter import format_modules_response, format_module_folders_response

app = FastAPI(
    title="Birla CCTV Analytics Gateway",
    version="0.1.0",
    description="Unified backend for CCTV analytics modules.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "gateway"}


@app.get("/api/modules")
def list_modules() -> dict:
    return format_modules_response()


@app.get("/api/modules/folders")
def list_module_folders() -> dict:
    return format_module_folders_response()


app.include_router(helmet.router, prefix="/api/helmet", tags=["helmet"])
app.include_router(fire_smoke.router, prefix="/api/fire-smoke", tags=["fire-smoke"])
app.include_router(intrusion.router, prefix="/api/intrusion", tags=["intrusion"])
app.include_router(speed.router, prefix="/api/speed", tags=["speed"])
app.include_router(violence.router, prefix="/api/violence", tags=["violence"])
app.include_router(snapshots_router, prefix="/api/snapshots", tags=["snapshots"])
