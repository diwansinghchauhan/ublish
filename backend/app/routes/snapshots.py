import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config.settings import MODULES
from app.services.folder_inspector import get_base_path

router = APIRouter()


def get_snapshot_folder(module_key: str) -> Optional[Path]:
    """Get the snapshot folder path for a module."""
    module_config = MODULES.get(module_key)
    if not module_config:
        return None
    
    base_path = get_base_path()
    module_path = base_path / module_config.source_folder
    
    # Map module keys to their snapshot folder names
    snapshot_folders = {
        "helmet": "helmet_snapshots",
        "fire_smoke": "fire_snapshots",
        "intrusion": "intrusion_snapshots",
        "speed": "speed_snapshots",
        "violence": "crowd_snapshots",  # Main violence stream (test.py)
    }
    
    folder_name = snapshot_folders.get(module_key)
    if not folder_name:
        return None
    
    snapshot_path = module_path / folder_name
    return snapshot_path if snapshot_path.exists() else None


def get_violence_crowd_snapshot_folder() -> Optional[Path]:
    """Get the crowd violence snapshot folder path."""
    base_path = get_base_path()
    module_path = base_path / "VIOLENCE-10.147.31.175"
    snapshot_path = module_path / "crowd_violence_snapshots"
    return snapshot_path if snapshot_path.exists() else None


@router.get("/{module}/snapshots")
async def list_snapshots(module: str) -> dict:
    """List all snapshots for a module."""
    snapshot_folder = get_snapshot_folder(module)
    
    if not snapshot_folder:
        return {
            "module": module,
            "snapshots": [],
            "count": 0,
        }
    
    # Get all image files
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    snapshots = []
    
    for file in sorted(snapshot_folder.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if file.suffix.lower() in image_extensions:
            snapshots.append({
                "filename": file.name,
                "path": str(file.relative_to(get_base_path())),
                "size": file.stat().st_size,
                "modified": file.stat().st_mtime,
            })
    
    return {
        "module": module,
        "snapshots": snapshots,
        "count": len(snapshots),
    }


@router.get("/{module}/snapshots/{filename}")
async def get_snapshot(module: str, filename: str):
    """Get a specific snapshot file."""
    snapshot_folder = get_snapshot_folder(module)
    
    if not snapshot_folder:
        raise HTTPException(status_code=404, detail="Snapshot folder not found")
    
    file_path = snapshot_folder / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Snapshot not found")
    
    return FileResponse(file_path)


@router.get("/{module}/snapshots-latest")
async def get_latest_snapshot(module: str) -> dict:
    """Get the most recent snapshot for a module."""
    snapshot_folder = get_snapshot_folder(module)
    
    if not snapshot_folder:
        return {
            "module": module,
            "latest": None,
        }
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    files = [f for f in snapshot_folder.iterdir() if f.suffix.lower() in image_extensions]
    
    if not files:
        return {
            "module": module,
            "latest": None,
        }
    
    latest = max(files, key=lambda x: x.stat().st_mtime)
    
    return {
        "module": module,
        "latest": {
            "filename": latest.name,
            "path": str(latest.relative_to(get_base_path())),
            "size": latest.stat().st_size,
            "modified": latest.stat().st_mtime,
        },
    }


# =====================
# Crowd Violence Endpoints
# =====================

@router.get("/violence/crowd-snapshots")
async def list_crowd_violence_snapshots() -> dict:
    """List all crowd violence snapshots."""
    snapshot_folder = get_violence_crowd_snapshot_folder()
    
    if not snapshot_folder:
        return {
            "module": "violence_crowd",
            "snapshots": [],
            "count": 0,
        }
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    snapshots = []
    
    for file in sorted(snapshot_folder.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if file.suffix.lower() in image_extensions:
            snapshots.append({
                "filename": file.name,
                "path": str(file.relative_to(get_base_path())),
                "size": file.stat().st_size,
                "modified": file.stat().st_mtime,
            })
    
    return {
        "module": "violence_crowd",
        "snapshots": snapshots,
        "count": len(snapshots),
    }


@router.get("/violence/crowd-snapshots/{filename}")
async def get_crowd_violence_snapshot(filename: str):
    """Get a specific crowd violence snapshot file."""
    snapshot_folder = get_violence_crowd_snapshot_folder()
    
    if not snapshot_folder:
        raise HTTPException(status_code=404, detail="Snapshot folder not found")
    
    file_path = snapshot_folder / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Snapshot not found")
    
    return FileResponse(file_path)


@router.get("/violence/crowd-snapshots-latest")
async def get_latest_crowd_violence_snapshot() -> dict:
    """Get the most recent crowd violence snapshot."""
    snapshot_folder = get_violence_crowd_snapshot_folder()
    
    if not snapshot_folder:
        return {
            "module": "violence_crowd",
            "latest": None,
        }
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    files = [f for f in snapshot_folder.iterdir() if f.suffix.lower() in image_extensions]
    
    if not files:
        return {
            "module": "violence_crowd",
            "latest": None,
        }
    
    latest = max(files, key=lambda x: x.stat().st_mtime)
    
    return {
        "module": "violence_crowd",
        "latest": {
            "filename": latest.name,
            "path": str(latest.relative_to(get_base_path())),
            "size": latest.stat().st_size,
            "modified": latest.stat().st_mtime,
        },
    }


# =====================
# Generic File Serving
# =====================

@router.get("/file")
async def get_snapshot_file(path: str):
    """Serve a snapshot file by relative path from workspace root."""
    base_path = get_base_path()
    requested_path = base_path / path
    
    # Security: Ensure the path is within the workspace
    try:
        requested_path.resolve().relative_to(base_path.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not requested_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    if not requested_path.is_file():
        raise HTTPException(status_code=400, detail="Not a file")
    
    return FileResponse(requested_path)
