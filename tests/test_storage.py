import base64
import httpx
import pytest
from diagramador_mcp import storage


class _FakeResponse:
    def __init__(self, status_code: int, json_data: dict | None = None):
        self.status_code = status_code
        self._json = json_data or {}

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            req = httpx.Request("GET", "https://api.github.com")
            resp = httpx.Response(self.status_code, request=req)
            raise httpx.HTTPStatusError("GitHub API error", request=req, response=resp)


@pytest.mark.asyncio
async def test_host_compiled_asset_local_fallback(isolated_runtime_env):
    url = await storage.host_compiled_asset("diagrams", "abc123.png", b"PNG_BYTES")
    assert url == "https://ava.exemplo.edu.br/assets/diagrams/abc123.png"
    saved = isolated_runtime_env / "diagrams" / "abc123.png"
    assert saved.exists()
    assert saved.read_bytes() == b"PNG_BYTES"


@pytest.mark.asyncio
async def test_host_compiled_asset_github_cdn_uploads_when_missing(monkeypatch):
    monkeypatch.setattr(storage, "GITHUB_TOKEN", "ghp_test_token")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_REPO", "Juscostajr/diagramador-mcp")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_BRANCH", "assets")

    calls = []

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None, headers=None):
            calls.append(("GET", url, params))
            if "/git/ref/heads/assets" in url:
                return _FakeResponse(200)
            return _FakeResponse(404)

        async def put(self, url, json=None, headers=None):
            calls.append(("PUT", url, json))
            return _FakeResponse(201)

    monkeypatch.setattr(storage.httpx, "AsyncClient", FakeAsyncClient)

    raw_bytes = b"\x89PNG_FAKE_DIAGRAM"
    url = await storage.host_compiled_asset("charts", "deadbeef.png", raw_bytes)

    assert url == "https://cdn.jsdelivr.net/gh/Juscostajr/diagramador-mcp@assets/charts/deadbeef.png"
    put_calls = [c for c in calls if c[0] == "PUT"]
    assert len(put_calls) == 1
    payload = put_calls[0][2]
    assert payload["branch"] == "assets"
    assert base64.b64decode(payload["content"]) == raw_bytes


@pytest.mark.asyncio
async def test_host_compiled_asset_github_cdn_skips_put_on_cache_hit(monkeypatch):
    monkeypatch.setattr(storage, "GITHUB_TOKEN", "ghp_test_token")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_REPO", "Juscostajr/diagramador-mcp")

    put_count = 0

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None, headers=None):
            return _FakeResponse(200)

        async def put(self, url, json=None, headers=None):
            nonlocal put_count
            put_count += 1
            return _FakeResponse(201)

    monkeypatch.setattr(storage.httpx, "AsyncClient", FakeAsyncClient)

    url = await storage.host_compiled_asset("diagrams", "cached.png", b"DATA")
    assert "cached.png" in url
    assert put_count == 0


@pytest.mark.asyncio
async def test_host_compiled_asset_creates_branch_when_missing(monkeypatch):
    monkeypatch.setattr(storage, "GITHUB_TOKEN", "ghp_test_token")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_REPO", "Juscostajr/diagramador-mcp")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_BRANCH", "assets")

    post_calls = []

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None, headers=None):
            if url.endswith("/repos/Juscostajr/diagramador-mcp"):
                return _FakeResponse(200, {"default_branch": "main"})
            if "/git/ref/heads/main" in url:
                return _FakeResponse(200, {"object": {"sha": "1111111111111111111111111111111111111111"}})
            return _FakeResponse(404)

        async def post(self, url, json=None, headers=None):
            post_calls.append((url, json))
            return _FakeResponse(201)

        async def put(self, url, json=None, headers=None):
            return _FakeResponse(201)

    monkeypatch.setattr(storage.httpx, "AsyncClient", FakeAsyncClient)

    url = await storage.host_compiled_asset("diagrams", "newbranch.png", b"PNG_DATA")
    assert url == "https://cdn.jsdelivr.net/gh/Juscostajr/diagramador-mcp@assets/diagrams/newbranch.png"
    assert len(post_calls) == 1
    assert post_calls[0][1]["ref"] == "refs/heads/assets"
