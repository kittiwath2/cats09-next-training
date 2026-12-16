"""Local-only application configuration."""

import os
from pathlib import Path


def default_private_data_root() -> Path:
    """Default storage outside Git and the AI workspace for unmasked agency datasets."""
    env_root = os.environ.get("CATS_NEXT_PRIVATE_DATA_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else (Path.home() / "AppData" / "Local")
        return (base / "CATS-Next" / "private_data").resolve()
    return (Path.home() / ".cats-next-private").resolve()


BASE_DIR = Path(__file__).resolve().parent
DATA_ROOT = Path(os.environ.get("CATS_NEXT_DATA_ROOT", BASE_DIR / "local_data")).resolve()
DATASETS_ROOT = DATA_ROOT / "datasets"
PRIVATE_DATA_ROOT = default_private_data_root()
PRIVATE_DATASETS_ROOT = PRIVATE_DATA_ROOT / "datasets"
# Mode 2 of the DBF/FPT import page offers the privacy policy JSON files placed in this folder (outside Git).
PRIVACY_POLICIES_ROOT = DATA_ROOT / "privacy-policies"
# Relationships counted after a DBF/FPT import come from the published Data Dictionary.
DICTIONARY_JSON = BASE_DIR / "docs" / "data-dictionary" / "mem-loan-1.9.json"
HOST = "127.0.0.1"
PORT = int(os.environ.get("CATS_NEXT_PORT", "8080"))
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]

# Default safety limits for local ZIP intake (overridable in app.config for tests).
MAX_TRAINING_ZIP_BYTES = 512 * 1024 * 1024       # 512 MiB compressed training package
MAX_AGENCY_ZIP_BYTES = 256 * 1024 * 1024         # 256 MiB compressed DBF/FPT archive
MAX_ZIP_FILES = 500
MAX_ZIP_MEMBER_BYTES = 512 * 1024 * 1024         # 512 MiB per extracted file
MAX_ZIP_UNCOMPRESSED_BYTES = 1024 * 1024 * 1024  # 1 GiB total extracted bytes
