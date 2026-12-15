import pytest
from diagramador_mcp import codepen_bridge, compilers, config, server, storage


@pytest.fixture(autouse=True)
def isolated_runtime_env(tmp_path, monkeypatch):
    """Isola diretório de assets e variáveis externas em todos os testes."""
    assets_root = tmp_path / "assets"
    (assets_root / "diagrams").mkdir(parents=True, exist_ok=True)
    (assets_root / "charts").mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(config, "ASSETS_DIR", assets_root)
    monkeypatch.setattr(storage, "ASSETS_DIR", assets_root)
    monkeypatch.setattr(server, "ASSETS_DIR", assets_root)

    monkeypatch.setattr(config, "PUBLIC_BASE_URL", "https://ava.exemplo.edu.br")
    monkeypatch.setattr(storage, "PUBLIC_BASE_URL", "https://ava.exemplo.edu.br")

    monkeypatch.setattr(config, "GITHUB_TOKEN", "")
    monkeypatch.setattr(storage, "GITHUB_TOKEN", "")
    monkeypatch.setattr(config, "GITHUB_ASSETS_REPO", "")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_REPO", "")
    monkeypatch.setattr(config, "GITHUB_ASSETS_BRANCH", "assets")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_BRANCH", "assets")

    monkeypatch.setattr(config, "CODEPEN_MCP_URL", "")
    monkeypatch.setattr(codepen_bridge, "CODEPEN_MCP_URL", "")

    monkeypatch.setattr(config, "KROKI_BASE_URL", "https://kroki.mock.local")
    monkeypatch.setattr(compilers, "KROKI_BASE_URL", "https://kroki.mock.local")

    return assets_root
