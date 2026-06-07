from fastapi import APIRouter, HTTPException

from app.clients.module_client import check_module_health, proxy_get
from app.config.settings import VIOLENCE_STREAMS, MODULES
from app.services.folder_inspector import get_module_folder_status, get_base_path

router = APIRouter()
MODULE_KEY = "violence"


def get_violence_cameras() -> dict:
    """Get violence detection streams as cameras for frontend."""
    cameras = []
    for stream in VIOLENCE_STREAMS:
        cameras.append({
            "id": stream.stream_key,
            "name": stream.name,
            "location": "Violence Detection",
            "status": "inactive"
        })
    return {"cameras": cameras}


@router.get("/health")
async def violence_health():
    module_status = await check_module_health(MODULE_KEY)
    return {
        "status": "ok" if module_status.reachable else "offline",
        "module": module_status,
        "folder_status": get_module_folder_status(MODULE_KEY),
        "streams": [stream.model_dump() for stream in VIOLENCE_STREAMS],
    }


@router.get("/events")
async def violence_events():
    result = await proxy_get(MODULE_KEY, "/events")
    if result.ok:
        return result.data
    return {"events": []}


@router.get("/cameras")
async def violence_cameras():
    result = await proxy_get(MODULE_KEY, "/cameras")
    if result.ok:
        return result.data
    return get_violence_cameras()
