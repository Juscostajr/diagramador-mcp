import os
from pathlib import Path

KROKI_BASE_URL = os.getenv("KROKI_BASE_URL", "[https://kroki.io](https://kroki.io)").rstrip("/")
CODEPEN_MCP_URL = os.getenv("CODEPEN_MCP_URL", "").strip()

# Hospedagem gratuita via GitHub Branch + jsDelivr CDN
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_ASSETS_REPO = os.getenv("GITHUB_ASSETS_REPO", "").strip()
GITHUB_ASSETS_BRANCH = os.getenv("GITHUB_ASSETS_BRANCH", "assets").strip()

# Fallback local / servidor HTTP próprio
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")
ASSETS_DIR = Path(os.getenv("ASSETS_DIR", "./.diagramador_assets"))

for _bucket in ("diagrams", "charts"):
    (ASSETS_DIR / _bucket).mkdir(parents=True, exist_ok=True)
