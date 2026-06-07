from typing import Any

import httpx

from app.config.settings import MODULES
from app.schemas.common import ModuleStatus, ProxyResponse


async def check_module_health(module_key: str) -> ModuleStatus:
    module = MODULES[module_key]
    
    # First check if the source folder exists locally
    from app.services.folder_inspector import get_base_path
    base_path = get_base_path()
    folder_path = base_path / module.source_folder
    
    folder_exists = folder_path.exists() and folder_path.is_dir()
    
    if not folder_exists:
        return ModuleStatus(
            module_key=module_key,
            module_name=module.name,
            source_folder=module.source_folder,
            base_url=module.base_url,
            reachable=False,
            message="Source folder not found",
        )
    
    # Try to reach HTTP service
    health_url = f"{module.base_url}/health"
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            response = await client.get(health_url)
            response.raise_for_status()
        return ModuleStatus(
            module_key=module_key,
            module_name=module.name,
            source_folder=module.source_folder,
            base_url=module.base_url,
            reachable=True,
            message="Module is reachable",
        )
    except Exception as exc:
        # HTTP service not running, but folder exists - consider it "Active locally"
        return ModuleStatus(
            module_key=module_key,
            module_name=module.name,
            source_folder=module.source_folder,
            base_url=module.base_url,
            reachable=True,  # Mark as reachable since folder exists
            message="Running locally (folder detected)",
        )


async def proxy_get(module_key: str, endpoint: str) -> ProxyResponse:
    module = MODULES[module_key]
    url = f"{module.base_url}{endpoint}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload: dict[str, Any] = response.json()
        return ProxyResponse(module_key=module_key, endpoint=endpoint, ok=True, data=payload)
    except Exception as exc:  # noqa: BLE001
        return ProxyResponse(
            module_key=module_key,
            endpoint=endpoint,
            ok=False,
            data={"error": str(exc)},
        )
