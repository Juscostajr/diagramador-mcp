import os
import httpx
import pytest
from diagramador_mcp import compilers, server, storage, templates
from diagramador_mcp.schemas import (
    BlocoCodigoInterativo,
    BlocoGrafico,
    BlocoGrid,
    CardGrid,
    SerieGrafico,
)


# ------------------------------------------------------------------------------
# 1. Testes na camada de protocolo FastMCP (JSON Schema, call_tool, resources)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_fastmcp_protocol_tools_resources_and_prompts():
    tools = await server.mcp.list_tools()
    tool_names = {t.name for t in tools}
    expected_tools = {
        "render_apostila_lote",
        "render_componente_avulso",
        "render_diagrama_mermaid",
        "render_diagrama_plantuml",
        "render_grafico",
        "render_codigo_interativo_codepen",
        "render_codigo_estatico",
        "validar_html_ava",
    }
    assert expected_tools.issubset(tool_names)

    # Invoca via protocolo MCP enviando dicionários crus (como um LLM faz)
    res_lote = await server.mcp.call_tool(
        "render_apostila_lote",
        {
            "blocos": [
                {"tipo": "titulo_h1", "conteudo": "Teste via Protocolo MCP"},
                {"tipo": "dica", "conteudo": "Validando coerção Pydantic via JSON-RPC."},
            ]
        },
    )
    blocks = res_lote[0] if isinstance(res_lote, tuple) else res_lote
    texto_saida = "".join(c.text for c in blocks if hasattr(c, "text"))
    assert "Teste via Protocolo MCP" in texto_saida

    # Valida leitura de Resource via URI
    res_matriz = await server.mcp.read_resource("diagramador://matriz-pedagogica")
    conteudo_matriz = "".join(r.content for r in res_matriz)
    assert "diagrama_mermaid" in conteudo_matriz

    # Valida execução de Prompt via protocolo
    prompt_res = await server.mcp.get_prompt(
        "diagramar_apostila", {"conteudo_aula": "Introdução a Docker"}
    )
    assert "Introdução a Docker" in prompt_res.messages[0].content.text


def test_server_main_entrypoint_selects_transport(monkeypatch):
    called = {}

    def fake_run(transport="stdio"):
        called["transport"] = transport

    monkeypatch.setattr(server.mcp, "run", fake_run)

    monkeypatch.setenv("MCP_TRANSPORT", "stdio")
    server.main()
    assert called["transport"] == "stdio"

    monkeypatch.setenv("MCP_TRANSPORT", "streamable-http")
    monkeypatch.setenv("PORT", "9123")
    server.main()
    assert called["transport"] == "streamable-http"
    assert server.mcp.settings.port == 9123


# ------------------------------------------------------------------------------
# 2. Caminhos de erro e customização nos compiladores (Kroki & Matplotlib)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_mermaid_preserves_custom_init_directive(monkeypatch):
    captured = {}

    class FakeOkResponse:
        status_code = 200
        content = b"\x89PNG\r\n\x1a\nCUSTOM"

        def raise_for_status(self):
            pass

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, content=None, headers=None):
            captured["body"] = content.decode("utf-8")
            return FakeOkResponse()

    monkeypatch.setattr(compilers.httpx, "AsyncClient", lambda *a, **kw: FakeClient())

    custom_src = "%%{init: {'theme': 'forest'}}%%\nflowchart TD\n  A-->B"
    await compilers.compile_and_host_diagram("mermaid", custom_src, "png")
    assert captured["body"].count("%%{init:") == 1
    assert "'forest'" in captured["body"]


@pytest.mark.asyncio
async def test_kroki_400_syntax_error_raises_clear_exception(monkeypatch):
    class Fake400Response:
        status_code = 400
        text = "Syntax error in graph at line 2"

        def raise_for_status(self):
            req = httpx.Request("POST", "https://kroki.mock.local/mermaid/png")
            raise httpx.HTTPStatusError("400 Bad Request", request=req, response=self)

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, content=None, headers=None):
            return Fake400Response()

    monkeypatch.setattr(compilers.httpx, "AsyncClient", lambda *a, **kw: FakeClient())

    with pytest.raises(Exception, match="Syntax error|400"):
        await compilers.compile_and_host_diagram("mermaid", "flowchart INVALIDO ???", "png")


@pytest.mark.asyncio
async def test_chart_mismatched_series_length_raises_value_error():
    spec = BlocoGrafico(
        tipo="grafico",
        subtipo="barras",
        titulo="Séries Desalinhadas",
        categorias=["A", "B", "C"],
        series=[SerieGrafico(nome="Incompleta", valores=[10.0, 20.0])],
        fonte="Teste, 2026",
    )
    with pytest.raises(ValueError):
        await compilers.compile_and_host_chart(spec)


# ------------------------------------------------------------------------------
# 3. Integração templates -> CodePen Bridge e CardGrid(is_codigo=True)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_template_calls_codepen_bridge_when_pen_id_missing(monkeypatch):
    async def fake_criar_pen(titulo, html_code, css_code, js_code):
        assert titulo == "Lab Dinâmico"
        return "BRIDGE777"

    monkeypatch.setattr(templates, "criar_pen_via_mcp", fake_criar_pen)

    bloco = BlocoCodigoInterativo(
        tipo="codigo_interativo",
        titulo="Lab Dinâmico",
        instrucoes="Teste automático via bridge",
        html="<h1>Olá</h1>",
        usar_mcp_codepen=True,
    )
    rendered = await templates.render_componente_async(bloco)
    assert "https://codepen.io/embed/BRIDGE777?default-tab=&editable=true&theme-id=dark" in rendered


@pytest.mark.asyncio
async def test_grid_card_with_is_codigo_true_renders_monospace_box():
    bloco = BlocoGrid(
        tipo="grid_2_colunas",
        cards=[
            CardGrid(icone="💻", titulo="Comando", descricao="docker compose up -d", is_codigo=True),
            CardGrid(icone="📄", titulo="Descrição", descricao="Sobe os containers em background.", is_codigo=False),
        ],
    )
    rendered = await templates.render_componente_async(bloco)
    assert "Consolas,monospace" in rendered
    assert "docker compose up -d" in rendered


# ------------------------------------------------------------------------------
# 4. Concorrência / HTTP 422 no GitHub Storage
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_storage_handles_422_race_condition_gracefully(monkeypatch):
    monkeypatch.setattr(storage, "GITHUB_TOKEN", "ghp_test")
    monkeypatch.setattr(storage, "GITHUB_ASSETS_REPO", "Juscostajr/diagramador-mcp")

    class FakeResponse:
        def __init__(self, status_code, data=None):
            self.status_code = status_code
            self._data = data or {}

        def json(self):
            return self._data

        def raise_for_status(self):
            if self.status_code >= 400:
                req = httpx.Request("PUT", "https://api.github.com")
                raise httpx.HTTPStatusError("Error", request=req, response=self)

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None, headers=None):
            if "/git/ref/heads/" in url:
                return FakeResponse(200)
            return FakeResponse(404)

        async def put(self, url, json=None, headers=None):
            # Simula outro worker criando o mesmo arquivo milissegundos antes
            return FakeResponse(422, {"message": "Invalid request. \"sha\" wasn't supplied."})

    monkeypatch.setattr(storage.httpx, "AsyncClient", lambda *a, **kw: FakeClient())

    url = await storage.host_compiled_asset("diagrams", "race.png", b"BYTES")
    assert url.endswith("/diagrams/race.png")
