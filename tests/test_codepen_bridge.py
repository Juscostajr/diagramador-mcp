from types import SimpleNamespace
import pytest
from diagramador_mcp import codepen_bridge


@pytest.mark.asyncio
async def test_codepen_bridge_returns_none_when_url_not_configured():
    pen_id = await codepen_bridge.criar_pen_via_mcp("Lab", "<h1>Oi</h1>", "", "")
    assert pen_id is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tool_response_text,expected_id",
    [
        ('{"pen": {"id": "AbCdEf12"}}', "AbCdEf12"),
        ('{"pen_id": "XyZ98765"}', "XyZ98765"),
        ("Pen publicado em https://codepen.io/juscostajr/pen/QwErTy99 com sucesso", "QwErTy99"),
    ],
)
async def test_codepen_bridge_parses_multiple_response_formats(
    monkeypatch, tool_response_text, expected_id
):
    monkeypatch.setattr(codepen_bridge, "CODEPEN_MCP_URL", "https://mcp-codepen.local/mcp")

    class FakeStreamCtx:
        async def __aenter__(self):
            return ("read", "write", None)

        async def __aexit__(self, *args):
            pass

    class FakeClientSession:
        def __init__(self, r, w):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def initialize(self):
            pass

        async def call_tool(self, name, arguments):
            assert name == "create_pen"
            assert arguments["access"] == "Public"
            return SimpleNamespace(content=[SimpleNamespace(text=tool_response_text)])

    monkeypatch.setattr(codepen_bridge, "streamable_http_client", lambda url: FakeStreamCtx())
    monkeypatch.setattr(codepen_bridge, "ClientSession", FakeClientSession)

    pen_id = await codepen_bridge.criar_pen_via_mcp("Simulador", "<div></div>", "", "")
    assert pen_id == expected_id


@pytest.mark.asyncio
async def test_codepen_bridge_swallows_network_errors_for_fallback(monkeypatch):
    monkeypatch.setattr(codepen_bridge, "CODEPEN_MCP_URL", "https://mcp-codepen.local/mcp")

    def broken_client(url):
        raise RuntimeError("Conexão recusada")

    monkeypatch.setattr(codepen_bridge, "streamable_http_client", broken_client)

    pen_id = await codepen_bridge.criar_pen_via_mcp("Simulador", "<div></div>", "", "")
    assert pen_id is None
