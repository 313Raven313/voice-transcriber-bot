from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

STORAGE_DIR = BASE_DIR / "storage"

TEMP_DIR = STORAGE_DIR / "temp"

TEMP_DIR.mkdir(
    parents=True,
    exist_ok=True,
)