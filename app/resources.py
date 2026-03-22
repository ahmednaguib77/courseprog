import sys
from pathlib import Path

def resource_path(rel_path: str) -> str:
    """
    يرجع مسار ملف داخل المشروع سواء أثناء التطوير أو داخل PyInstaller onefile.
    """
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parents[1]))
    return str(Path(base) / rel_path)
