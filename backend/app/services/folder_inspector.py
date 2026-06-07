from pathlib import Path

from app.config.settings import MODULES


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]


def get_base_path() -> Path:
    """Get the workspace root path."""
    return WORKSPACE_ROOT


def get_module_folder_status(module_key: str) -> dict:
    module = MODULES[module_key]
    folder_path = WORKSPACE_ROOT / module.source_folder

    folder_exists = folder_path.exists() and folder_path.is_dir()
    scripts: list[str] = []
    artifact_dirs_present: list[str] = []

    if folder_exists:
        scripts = sorted([path.name for path in folder_path.glob("*.py")])

        known_artifact_dirs = [
            "fire_snapshots",
            "helmet_snapshots",
            "intrusion_snapshots",
            "speed_snapshots",
            "crowd_snapshots",
            "crowd_violence_snapshots",
            "fire_alerts",
            "intrusions",
            "uploads",
            "roi",
            "model",
            "MODEL",
        ]
        artifact_dirs_present = sorted(
            [
                name
                for name in known_artifact_dirs
                if (folder_path / name).exists() and (folder_path / name).is_dir()
            ]
        )

    return {
        "module_key": module_key,
        "source_folder": module.source_folder,
        "folder_exists": folder_exists,
        "folder_path": str(folder_path),
        "script_count": len(scripts),
        "scripts": scripts,
        "artifact_dirs": artifact_dirs_present,
    }


def get_all_modules_folder_status() -> dict[str, dict]:
    return {key: get_module_folder_status(key) for key in MODULES}
