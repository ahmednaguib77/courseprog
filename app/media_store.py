from pathlib import Path
import shutil
import uuid

from .paths import media_dir

ALLOWED_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

def save_to_media(src_path: str, subfolder: str) -> str:
    """
    Copies src_path into AppData/media/<subfolder>/ and returns relative path (for DB).
    Example return: 'customers/8f3a...c1.jpg'
    """
    if not src_path:
        raise ValueError("src_path is empty")

    src = Path(src_path)
    if not src.exists():
        raise FileNotFoundError(f"File not found: {src_path}")

    ext = src.suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError(f"Unsupported image type: {ext}")

    dest_folder = media_dir() / subfolder
    dest_folder.mkdir(parents=True, exist_ok=True)

    dest_name = f"{uuid.uuid4().hex}{ext}"
    dest = dest_folder / dest_name

    shutil.copy2(src, dest)
    # return relative path for DB
    return f"{subfolder}/{dest_name}"

def is_relative_media_path(p: str | None) -> bool:
    if not p:
        return False
    # Our convention: stored paths contain '/' and do not start with drive letter
    return (":" not in p) and (p.startswith("customers/") or p.startswith("certificates/"))
