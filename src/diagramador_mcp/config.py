import os
import tempfile
from pathlib import Path


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


KROKI_BASE_URL = _env("KROKI_BASE_URL", "https://kroki.io").rstrip("/")
CODEPEN_MCP_URL = _env("CODEPEN_MCP_URL", "")

# Hospedagem gratuita via GitHub Branch + jsDelivr CDN
GITHUB_TOKEN = _env("GITHUB_TOKEN", "")
GITHUB_ASSETS_REPO = _env("GITHUB_ASSETS_REPO", "")
GITHUB_ASSETS_BRANCH = _env("GITHUB_ASSETS_BRANCH", "assets")

# Fallback local seguro (sem I/O de disco no import)
PUBLIC_BASE_URL = _env("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")
_default_assets_dir = Path(tempfile.gettempdir()) / "diagramador_assets"
ASSETS_DIR = Path(_env("ASSETS_DIR", str(_default_assets_dir)))
