import asyncio
from diagramador_mcp.highlighter import highlight_darcula_inline
from diagramador_mcp.sanitizer import audit_ava_html, sanitize_ava_html
from diagramador_mcp.schemas import (
    BlocoCodigoDarcula,
    BlocoGrafico,
    BlocoObjetivos,
    SerieGrafico,
)
from diagramador_mcp.templates import render_apostila_completa_async


def test_darcula_highlighting():
    html_code = highlight_darcula_inline('def soma(a, b):\n    return "ok"', "python")
    assert "#cc7832" in html_code
    assert "#ffc66d" in html_code
    assert "#6a8759" in html_code


def test_sanitizer_blocks_structural_tags():
    dirty = '<html><body><style>p{color:red}</style><p style="color:#fff">Teste</p></body></html>'
    clean = sanitize_ava_html(dirty)
    assert "<html" not in clean
    assert "<style" not in clean
    assert audit_ava_html(clean)["valido"] is True


def test_render_lote_offline():
    blocos = [
        BlocoObjetivos(
            tipo="objetivos",
            itens=["Modelar pipelines Medalhão", "Auditar HTML inline para Moodle"],
        ),
        BlocoCodigoDarcula(
            tipo="codigo_darcula",
            linguagem="sql",
            cabecalho="Consulta Gold",
            codigo="SELECT cliente_id, SUM(valor) FROM vendas GROUP BY 1;",
        ),
        BlocoGrafico(
            tipo="grafico",
            subtipo="barras",
            titulo="Adoção de Lakehouse",
            categorias=["2024", "2025", "2026"],
            series=[SerieGrafico(nome="Empresas (%)", valores=[42, 61, 78])],
            unidade="%",
            fonte="Pesquisa Interna, 2026",
        ),
    ]
    saida = asyncio.run(render_apostila_completa_async(blocos))
    assert "<img src=" in saida
    assert audit_ava_html(saida)["valido"] is True
