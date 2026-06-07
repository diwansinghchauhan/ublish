"""
Format backend data to match frontend API contracts.
"""

from app.config.settings import MODULES
from app.services.folder_inspector import get_all_modules_folder_status


MODULE_DISPLAY_NAMES = {
    "helmet": "Helmet Detection",
    "fire_smoke": "Fire & Smoke Detection",
    "intrusion": "Intrusion Detection",
    "speed": "Speed Detection",
    "violence": "Violence Detection",
}

MODULE_ROUTES = {
    "helmet": "/helmet",
    "fire_smoke": "/fire-smoke",
    "intrusion": "/intrusion",
    "speed": "/speed",
    "violence": "/violence",
}


def format_modules_response() -> dict:
    """
    Format modules response for frontend.
    
    Returns:
    {
        modules: [
            {
                name: str,
                displayName: str,
                route: str,
                status?: str,
                health?: HealthResponse
            }
        ],
        folders: [
            {
                name: str,
                path: str,
                exists: bool,
                scripts?: str[],
                scriptCount?: int,
                artifacts?: str[]
            }
        ]
    }
    """
    folder_status = get_all_modules_folder_status()
    
    modules = []
    folders = []
    
    for key, module in MODULES.items():
        # Format module info
        modules.append({
            "name": key,
            "displayName": MODULE_DISPLAY_NAMES.get(key, module.name),
            "route": MODULE_ROUTES.get(key, f"/{key}"),
            "status": "online" if (key in folder_status and folder_status[key]["folder_exists"]) else "offline",
        })
        
        # Format folder info
        fs = folder_status.get(key, {})
        folders.append({
            "name": key,
            "path": fs.get("source_folder", module.source_folder),
            "exists": fs.get("folder_exists", False),
            "scripts": fs.get("scripts", []),
            "scriptCount": fs.get("script_count", 0),
            "artifacts": fs.get("artifact_dirs", []),
        })
    
    return {
        "modules": modules,
        "folders": folders,
    }


def format_module_folders_response() -> dict:
    """
    Format module folders response for frontend.
    
    Returns:
    {
        folders: [
            {
                name: str,
                path: str,
                exists: bool,
                scripts?: str[],
                scriptCount?: int,
                artifacts?: str[]
            }
        ]
    }
    """
    folder_status = get_all_modules_folder_status()
    
    folders = []
    for key, module in MODULES.items():
        fs = folder_status.get(key, {})
        folders.append({
            "name": key,
            "path": fs.get("source_folder", module.source_folder),
            "exists": fs.get("folder_exists", False),
            "scripts": fs.get("scripts", []),
            "scriptCount": fs.get("script_count", 0),
            "artifacts": fs.get("artifact_dirs", []),
        })
    
    return {
        "folders": folders,
    }
