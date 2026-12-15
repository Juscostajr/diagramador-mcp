import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    _src_dir = str(Path(__file__).resolve().parent.parent)
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import FileResponse, Response

from diagramador_mcp.config import ASSETS_DIR
from diagramador_mcp.sanitizer import audit_ava_html, sanitize_ava_html
from diagramador_mcp.schemas import (
    BlocoApostila,
    BlocoCodigoDarcula,
    BlocoCodigoInterativo,
    BlocoDiagramaMermaid,
    BlocoDiagramaPlantUML,
    BlocoGrafico,
    SerieGrafico,
)
from diagramador_mcp.templates import render_apostila_completa_async, render_componente_async

mcp = FastMCP(
    name="diagramador-ava",
    instructions=(
        "Servidor MCP de diagramação educacional para AVAs (Moodle/Canvas). "
        "Gera componentes HTML com CSS 100% inline em dark mode, compila e hospeda "
        "diagramas Mermaid e PlantUML, renderiza gráficos analíticos, gera blocos Darcula "
        "e integra laboratórios interativos no CodePen 2.0."
    ),
)

ASSET_FILENAME_RE = re.compile(r"^[a-f0-9]{64}\.(?:png|svg)$")


@mcp.custom_route("/assets/{bucket}/{filename}", methods=["GET"])
async def serve_compiled_asset(request: Request) -> Response:
    """Rota HTTP de fallback para servir assets compilados localmente."""
    bucket = request.path_params.get("bucket", "")
    filename = request.path_params.get("filename", "")

    if bucket not in {"diagrams", "charts"} or not ASSET_FILENAME_RE.match(filename):
        return Response(status_code=404, content="Asset não encontrado.")

    file_path = ASSETS_DIR / bucket / filename
    if not file_path.is_file():
        return Response(status_code=404, content="Asset não encontrado.")

    media_type = "image/svg+xml" if filename.endswith(".svg") else "image/png"
    return FileResponse(
        path=file_path,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@mcp.resource("diagramador://matriz-pedagogica")
def obter_matriz_pedagogica() -> str:
    """Diretrizes editoriais de seleção de cada bloco pedagógico."""
    return (
        "- objetivos: exclusivamente na abertura da apostila (3 a 5 competências).\n"
        "- codigo_darcula: trechos estáticos (Python, SQL, Bash, YAML, Java, C#).\n"
        "- codigo_interativo: laboratório HTML/CSS/JS publicado via MCP CodePen 2.0 (fallback srcdoc).\n"
        "- diagrama_mermaid: fluxogramas, sequência, arquitetura e ER compilados e hospedados.\n"
        "- diagrama_plantuml: diagramas UML formais compilados e hospedados.\n"
        "- grafico: visualizações quantitativas compiladas e hospedadas com fonte verificada.\n"
        "- grid_2_colunas: comparações lado a lado (ex: ETL vs ELT, SQL vs NoSQL).\n"
        "- grid_4_colunas: taxonomias ou pilares com exatamente 4 itens equivalentes.\n"
        "- piramide: camadas ou maturidade (ex: Arquitetura Medalhão, DIKW).\n"
        "- fluxo_circular: ciclos iterativos com 4 etapas (ex: PDCA, Ciclo de Dados).\n"
        "- passo_a_passo: tutoriais sequenciais numerados.\n"
        "- exemplo / contraexemplo / dica / alerta / estatistica / citacao / quiz / desafio / resumo."
    )


@mcp.resource("diagramador://paleta-dark")
def obter_paleta_dark() -> str:
    """Tokens hexadecimais oficiais do design system dark mode."""
    return (
        "background_base: #0f172a\n"
        "surface_card: #1e293b\n"
        "border_subtle: #334155\n"
        "accent_cyan: #38bdf8\n"
        "accent_blue: #2563eb\n"
        "accent_green: #22c55e\n"
        "accent_amber: #f59e0b\n"
        "accent_red: #ef4444\n"
        "ide_darcula_bg: #2b2b2b\n"
    )


@mcp.prompt("diagramar_apostila")
def prompt_diagramar_apostila(conteudo_aula: str) -> str:
    """Prompt estruturado para transformar texto bruto em apostila AVA completa."""
    return (
        "Atue como Diagramador de Apostilas Educacionais sênior.\n"
        "1. Leia o resource `diagramador://matriz-pedagogica`.\n"
        "2. Preserve 100% do texto original sem resumir ou omitir frases.\n"
        "3. Enriqueça com exemplos reais de mercado (iFood, Nubank, Uber, Mercado Livre, Spotify).\n"
        "4. Monte a lista ordenada de blocos JSON e invoque `render_apostila_lote`.\n"
        "5. Entregue apenas o código HTML final retornado pela ferramenta.\n\n"
        f"CONTEÚDO DA AULA:\n{conteudo_aula}"
    )


@mcp.tool()
async def render_apostila_lote(blocos: list[BlocoApostila]) -> str:
    """Compila e monta uma apostila completa em HTML/CSS 100% inline a partir de uma lista de blocos."""
    html_bruto = await render_apostila_completa_async(blocos)
    return sanitize_ava_html(html_bruto)


@mcp.tool()
async def render_componente_avulso(bloco: BlocoApostila) -> str:
    """Renderiza individualmente qualquer componente pedagógico tipado em HTML/CSS inline."""
    html_bruto = await render_componente_async(bloco)
    return sanitize_ava_html(html_bruto)


@mcp.tool()
async def render_diagrama_mermaid(
    titulo: str,
    codigo_mermaid: str,
    legenda: str | None = None,
    formato: str = "png",
) -> str:
    """Compila código Mermaid em dark mode, hospeda o arquivo e devolve o card HTML com <img>."""
    bloco = BlocoDiagramaMermaid(
        tipo="diagrama_mermaid",
        titulo=titulo,
        codigo_mermaid=codigo_mermaid,
        legenda=legenda,
        formato="svg" if formato == "svg" else "png",
    )
    return sanitize_ava_html(await render_componente_async(bloco))


@mcp.tool()
async def render_diagrama_plantuml(
    titulo: str,
    codigo_plantuml: str,
    legenda: str | None = None,
    formato: str = "png",
) -> str:
    """Compila código PlantUML em dark mode, hospeda o arquivo e devolve o card HTML com <img>."""
    bloco = BlocoDiagramaPlantUML(
        tipo="diagrama_plantuml",
        titulo=titulo,
        codigo_plantuml=codigo_plantuml,
        legenda=legenda,
        formato="svg" if formato == "svg" else "png",
    )
    return sanitize_ava_html(await render_componente_async(bloco))


@mcp.tool()
async def render_grafico(
    subtipo: str,
    titulo: str,
    categorias: list[str],
    series: list[SerieGrafico],
    fonte: str,
    subtitulo: str | None = None,
    unidade: str = "",
) -> str:
    """Compila gráfico analítico dark mode, hospeda o PNG e devolve o card HTML com <img>."""
    bloco = BlocoGrafico(
        tipo="grafico",
        subtipo=subtipo,  # type: ignore[arg-type]
        titulo=titulo,
        subtitulo=subtitulo,
        categorias=categorias,
        series=series,
        unidade=unidade,
        fonte=fonte,
    )
    return sanitize_ava_html(await render_componente_async(bloco))


@mcp.tool()
async def render_codigo_interativo_codepen(
    titulo: str,
    instrucoes: str,
    html: str = "",
    css: str = "",
    js: str = "",
    pen_id: str | None = None,
    altura_px: int = 420,
) -> str:
    """Publica no CodePen via MCP Bridge (ou usa pen_id existente) e gera o embed HTML inline."""
    bloco = BlocoCodigoInterativo(
        tipo="codigo_interativo",
        titulo=titulo,
        instrucoes=instrucoes,
        pen_id=pen_id,
        html=html,
        css=css,
        js=js,
        altura_px=altura_px,
    )
    return sanitize_ava_html(await render_componente_async(bloco))


@mcp.tool()
async def render_codigo_estatico(
    codigo: str,
    linguagem: str = "python",
    cabecalho: str = "Terminal / IDE",
) -> str:
    """Gera bloco de código estático Darcula com syntax highlighting inline."""
    bloco = BlocoCodigoDarcula(
        tipo="codigo_darcula",
        linguagem=linguagem,
        cabecalho=cabecalho,
        codigo=codigo,
    )
    return sanitize_ava_html(await render_componente_async(bloco))


@mcp.tool()
def validar_html_ava(html_content: str) -> dict:
    """Audita o HTML final contra tags estruturais proibidas e classes CSS externas."""
    return audit_ava_html(html_content)


def main() -> None:
    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if transport == "streamable-http":
        mcp.settings.host = os.getenv("HOST", "0.0.0.0")
        mcp.settings.port = int(os.getenv("PORT", "8000"))
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
