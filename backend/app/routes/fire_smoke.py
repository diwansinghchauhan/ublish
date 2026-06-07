from fastapi import APIRouter, HTTPException

from app.clients.module_client import check_module_health, proxy_get
from app.services.folder_inspector import get_module_folder_status, get_base_path
from app.config.settings import MODULES

router = APIRouter()
MODULE_KEY = "fire_smoke"


def get_module_cameras_from_folder(module_key: str) -> dict:
    """Get camera info from local folder."""
    module = MODULES.get(module_key)
    if not module:
        return {"cameras": []}
    
    base_path = get_base_path()
    folder_path = base_path / module.source_folder
    
    if not folder_path.exists():
        return {"cameras": []}
    
    cameras = [{
        "id": module_key,
        "name": module.name,
        "location": module.source_folder,
        "status": "inactive"
    }]
    
    return {"cameras": cameras}


@router.get("/health")
async def fire_smoke_health():
    module_status = await check_module_health(MODULE_KEY)
    return {
        "status": "ok" if module_status.reachable else "offline",
        "module": module_status,
        "folder_status": get_module_folder_status(MODULE_KEY),
    }


@router.get("/events")
async def fire_smoke_events():
    result = await proxy_get(MODULE_KEY, "/events")
    if result.ok:
        return result.data
    return {"events": []}


@router.get("/cameras")
async def fire_smoke_cameras():
    result = await proxy_get(MODULE_KEY, "/cameras")
    if result.ok:
        return result.data
    return get_module_cameras_from_folder(MODULE_KEY)
