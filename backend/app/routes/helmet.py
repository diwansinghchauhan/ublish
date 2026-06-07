from fastapi import APIRouter, HTTPException

from app.clients.module_client import check_module_health, proxy_get
from app.services.folder_inspector import get_module_folder_status, get_base_path
from app.config.settings import MODULES

router = APIRouter()
MODULE_KEY = "helmet"


def get_module_cameras_from_folder(module_key: str) -> dict:
    """Get camera info from local folder."""
    module = MODULES.get(module_key)
    if not module:
        return {"cameras": []}
    
    base_path = get_base_path()
    folder_path = base_path / module.source_folder
    
    if not folder_path.exists():
        return {"cameras": []}
    
    # Get RTSP URL from the script files if available
    cameras = []
    camera_info = {
        "id": module_key,
        "name": module.name,
        "location": module.source_folder,
        "status": "active"
    }
    cameras.append(camera_info)
    
    return {"cameras": cameras}


@router.get("/health")
async def helmet_health():
    module_status = await check_module_health(MODULE_KEY)
    return {
        "status": "ok" if module_status.reachable else "offline",
        "module": module_status,
        "folder_status": get_module_folder_status(MODULE_KEY),
    }


@router.get("/events")
async def helmet_events():
    # Try proxy first, fallback to local
    result = await proxy_get(MODULE_KEY, "/events")
    if result.ok:
        return result.data
    # Return empty events if proxy fails
    return {"events": []}


@router.get("/cameras")
async def helmet_cameras():
    # Try proxy first, fallback to local folder
    result = await proxy_get(MODULE_KEY, "/cameras")
    if result.ok:
        return result.data
    # Fallback to local camera info
    return get_module_cameras_from_folder(MODULE_KEY)
