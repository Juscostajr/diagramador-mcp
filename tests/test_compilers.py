import pytest
from diagramador_mcp import compilers
from diagramador_mcp.schemas import BlocoGrafico, SerieGrafico


@pytest.mark.asyncio
async def test_compile_mermaid_injects_dark_theme_and_deduplicates(monkeypatch, isolated_runtime_env):
    sent_bodies = []

    class FakeKrokiResponse:
        status_code = 200
        content = b"\x89PNG\r\n\x1a\nMERMAID"

        def raise_for_status(self):
            pass

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, content=None, headers=None):
            sent_bodies.append((url, content.decode("utf-8")))
            return FakeKrokiResponse()

    monkeypatch.setattr(compilers.httpx, "AsyncClient", FakeAsyncClient)

    src = "flowchart LR\n  A[Bronze] --> B[Silver] --> C[Gold]"
    url_1 = await compilers.compile_and_host_diagram("mermaid", src, "png")
    url_2 = await compilers.compile_and_host_diagram("mermaid", src, "png")

    assert url_1 == url_2
    assert url_1.startswith("https://ava.exemplo.edu.br/assets/diagrams/")
    assert url_1.endswith(".png")
    assert sent_bodies[0][0] == "https://kroki.mock.local/mermaid/png"
    assert "%%{init: {'theme': 'dark'" in sent_bodies[0][1]


@pytest.mark.asyncio
async def test_compile_plantuml_wraps_tags_and_applies_cyborg_theme(monkeypatch):
    captured = {}

    class FakeKrokiResponse:
        status_code = 200
        content = b"<svg width='200' height='100'></svg>"

        def raise_for_status(self):
            pass

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, content=None, headers=None):
            captured["url"] = url
            captured["body"] = content.decode("utf-8")
            return FakeKrokiResponse()

    monkeypatch.setattr(compilers.httpx, "AsyncClient", FakeAsyncClient)

    url = await compilers.compile_and_host_diagram("plantuml", "Alice -> Bob: Auth OK", "svg")
    assert url.endswith(".svg")
    assert captured["url"] == "https://kroki.mock.local/plantuml/svg"
    assert captured["body"].startswith("@startuml\n!theme cyborg")
    assert captured["body"].endswith("@enduml")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "subtipo",
    ["barras", "barras_horizontais", "linhas", "area", "pizza"],
)
async def test_compile_and_host_chart_all_subtypes_generate_valid_png(
    subtipo, isolated_runtime_env
):
    series = [SerieGrafico(nome="2025", valores=[35.0, 52.5, 12.5])]
    if subtipo != "pizza":
        series.append(SerieGrafico(nome="2026", valores=[48.0, 67.0, 21.0]))

    spec = BlocoGrafico(
        tipo="grafico",
        subtipo=subtipo,
        titulo=f"Teste Gráfico {subtipo}",
        subtitulo="Comparativo de adoção",
        categorias=["Spark", "DuckDB", "Polars"],
        series=series,
        unidade="%",
        fonte="Benchmark Interno, 2026",
    )

    url = await compilers.compile_and_host_chart(spec)
    filename = url.split("/")[-1]
    png_file = isolated_runtime_env / "charts" / filename

    assert png_file.exists()
    data = png_file.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(data) > 5_000
