import hashlib
import pytest
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from diagramador_mcp import server, templates


def test_mcp_resources_and_prompt():
    matriz = server.obter_matriz_pedagogica()
    assert "codigo_darcula" in matriz
    assert "diagrama_mermaid" in matriz
    assert "diagrama_plantuml" in matriz

    paleta = server.obter_paleta_dark()
    assert "#0f172a" in paleta
    assert "#38bdf8" in paleta

    prompt = server.prompt_diagramar_apostila("Aula sobre índices B-Tree em PostgreSQL.")
    assert "render_apostila_lote" in prompt
    assert "Aula sobre índices B-Tree em PostgreSQL." in prompt


@pytest.mark.asyncio
async def test_mcp_individual_tools_end_to_end(monkeypatch):
    async def fake_compile_diagram(engine: str, source: str, formato: str = "png") -> str:
        return f"https://cdn.exemplo.com/{engine}/ok.{formato}"

    monkeypatch.setattr(templates, "compile_and_host_diagram", fake_compile_diagram)

    mermaid_html = await server.render_diagrama_mermaid(
        titulo="Sequência OAuth2",
        codigo_mermaid="sequenceDiagram\nClient->>Auth: Token",
        legenda="Fluxo PKCE",
    )
    assert "Sequência OAuth2" in mermaid_html
    assert server.validar_html_ava(mermaid_html)["valido"] is True

    plantuml_html = await server.render_diagrama_plantuml(
        titulo="Caso de Uso",
        codigo_plantuml="User -> (Login)",
    )
    assert "Caso de Uso" in plantuml_html
    assert server.validar_html_ava(plantuml_html)["valido"] is True

    code_html = await server.render_codigo_estatico(
        codigo="SELECT NOW();",
        linguagem="sql",
        cabecalho="PostgreSQL",
    )
    assert "PostgreSQL" in code_html
    assert server.validar_html_ava(code_html)["valido"] is True


def test_http_asset_route_serves_valid_files_and_blocks_traversal(isolated_runtime_env):
    app = Starlette(
        routes=[
            Route("/assets/{bucket}/{filename}", server.serve_compiled_asset, methods=["GET"]),
        ]
    )
    client = TestClient(app)

    valid_hash = hashlib.sha256(b"diagrama_teste").hexdigest()
    png_filename = f"{valid_hash}.png"
    (isolated_runtime_env / "diagrams" / png_filename).write_bytes(b"\x89PNG\r\n\x1a\nOK")

    # 1. Arquivo válido retorna 200 com cache imutável
    resp_ok = client.get(f"/assets/diagrams/{png_filename}")
    assert resp_ok.status_code == 200
    assert resp_ok.headers["content-type"] == "image/png"
    assert "immutable" in resp_ok.headers["cache-control"]
    assert resp_ok.content == b"\x89PNG\r\n\x1a\nOK"

    # 2. Bucket inválido retorna 404
    resp_bad_bucket = client.get(f"/assets/secrets/{png_filename}")
    assert resp_bad_bucket.status_code == 404

    # 3. Nome fora do padrão SHA-256 retorna 404
    resp_bad_name = client.get("/assets/diagrams/arquivo_qualquer.png")
    assert resp_bad_name.status_code == 404

    # 4. SHA-256 válido mas inexistente retorna 404
    missing_hash = "0" * 64
    resp_missing = client.get(f"/assets/charts/{missing_hash}.png")
    assert resp_missing.status_code == 404


@pytest.mark.asyncio
async def test_mcp_batch_and_chart_and_codepen_tools():
    from diagramador_mcp.schemas import BlocoTexto, SerieGrafico

    avulso = await server.render_componente_avulso(
        BlocoTexto(tipo="paragrafo", conteudo="Texto avulso validado.")
    )
    assert "Texto avulso validado." in avulso

    lote = await server.render_apostila_lote(
        [
            BlocoTexto(tipo="titulo_h1", conteudo="Título do Lote"),
            BlocoTexto(tipo="paragrafo", conteudo="Parágrafo do lote."),
        ]
    )
    assert "Título do Lote" in lote
    assert server.validar_html_ava(lote)["valido"] is True

    chart_html = await server.render_grafico(
        subtipo="barras",
        titulo="Latência Média",
        categorias=["Antes", "Depois"],
        series=[SerieGrafico(nome="ms", valores=[320.0, 45.0])],
        unidade="ms",
        fonte="Telemetry, 2026",
    )
    assert "<img src=" in chart_html

    pen_html = await server.render_codigo_interativo_codepen(
        titulo="Demo Pen",
        instrucoes="Explore o código",
        pen_id="XYZ12345",
    )
    assert "codepen.io/embed/XYZ12345" in pen_html
