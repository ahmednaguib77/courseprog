from pathlib import Path
import os

def app_data_dir(app_name: str = "TrainingCenter") -> Path:
    base = os.getenv("LOCALAPPDATA") or str(Path.home())
    p = Path(base) / app_name
    p.mkdir(parents=True, exist_ok=True)
    return p

def db_path() -> Path:
    return app_data_dir() / "data.sqlite3"

def media_dir() -> Path:
    p = app_data_dir() / "media"
    p.mkdir(parents=True, exist_ok=True)
    return p

def media_abs(rel_path: str) -> Path:
    return media_dir() / rel_path
