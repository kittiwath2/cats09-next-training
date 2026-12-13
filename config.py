"""Local-only application configuration."""

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_ROOT = Path(os.environ.get("CATS_NEXT_DATA_ROOT", BASE_DIR / "local_data")).resolve()
DATASETS_ROOT = DATA_ROOT / "datasets"
HOST = "127.0.0.1"
PORT = int(os.environ.get("CATS_NEXT_PORT", "8080"))
