import pytest
from diagramador_mcp import templates
from diagramador_mcp.sanitizer import audit_ava_html, sanitize_ava_html
from diagramador_mcp.schemas import (
    BlocoCallout,
    BlocoCitacao,
    BlocoCodigoDarcula,
    BlocoCodigoInterativo,
    BlocoDiagramaMermaid,
    BlocoDiagramaPlantUML,
    BlocoEstatistica,
    BlocoFluxoCircular,
    BlocoGrafico,
    BlocoGrid,
    BlocoObjetivos,
    BlocoPassoAPasso,
    BlocoPiramide,
    BlocoQuiz,
    BlocoResumo,
    BlocoTexto,
    CardGrid,
    EtapaCircular,
    NivelPiramide,
    SerieGrafico,
)


@pytest.mark.asyncio
async def test_render_full_apostila_with_all_16_components_passes_ava_audit(monkeypatch):
    async def fake_compile_diagram(engine: str, source: str, formato: str = "png") -> str:
        return f"https://cdn.exemplo.com/{engine}/diagrama.{formato}"

    async def fake_compile_chart(spec) -> str:
        return "https://cdn.exemplo.com/charts/grafico.png"

    monkeypatch.setattr(templates, "compile_and_host_diagram", fake_compile_diagram)
    monkeypatch.setattr(templates, "compile_and_host_chart", fake_compile_chart)

    blocos = [
        BlocoTexto(tipo="titulo_h1", conteudo="Engenharia de Dados Moderna"),
        BlocoObjetivos(
            tipo="objetivos",
            itens=["Compreender pipelines ELT", "Aplicar arquitetura Medalhão"],
        ),
        BlocoTexto(tipo="subtitulo_h2", conteudo="1. Fundamentos"),
        BlocoTexto(tipo="paragrafo", conteudo="Big techs como Nubank e iFood escalam dados em camadas."),
        BlocoGrid(
            tipo="grid_2_colunas",
            cards=[
                CardGrid(icone="⚙️", titulo="ETL", descricao="Transforma antes de carregar."),
                CardGrid(icone="⚡", titulo="ELT", descricao="Carrega bruto e transforma no lakehouse."),
            ],
        ),
        BlocoGrid(
            tipo="grid_4_colunas",
            cards=[
                CardGrid(icone="1️⃣", titulo="Volume", descricao="Petabytes"),
                CardGrid(icone="2️⃣", titulo="Velocidade", descricao="Streaming"),
                CardGrid(icone="3️⃣", titulo="Variedade", descricao="Estruturado e JSON"),
                CardGrid(icone="4️⃣", titulo="Veracidade", descricao="Governança"),
            ],
        ),
        BlocoPiramide(
            tipo="piramide",
            niveis=[
                NivelPiramide(icone="🥇", rotulo="Gold (Negócio)", cor_fundo="#eab308"),
                NivelPiramide(icone="🥈", rotulo="Silver (Curado)", cor_fundo="#64748b"),
                NivelPiramide(icone="🥉", rotulo="Bronze (Bruto)", cor_fundo="#b45309"),
            ],
        ),
        BlocoFluxoCircular(
            tipo="fluxo_circular",
            etapas=[
                EtapaCircular(icone="📥", rotulo="Ingerir"),
                EtapaCircular(icone="🧹", rotulo="Limpar"),
                EtapaCircular(icone="📊", rotulo="Servir"),
                EtapaCircular(icone="🔍", rotulo="Monitorar"),
            ],
        ),
        BlocoPassoAPasso(
            tipo="passo_a_passo",
            passos=["Definir contrato de schema", "Implementar idempotência"],
        ),
        BlocoCallout(tipo="dica", conteudo="Prefira formatos colunares como Parquet/Delta."),
        BlocoCallout(tipo="alerta", conteudo="Evite small files no Object Storage."),
        BlocoCallout(tipo="exemplo", conteudo="Particionamento por data de evento."),
        BlocoCallout(tipo="contraexemplo", conteudo="Particionar por UUID de alta cardinalidade."),
        BlocoCallout(tipo="desafio", conteudo="Modele uma tabela fato incremental."),
        BlocoCitacao(tipo="citacao", texto="Sem dados, você é apenas mais uma pessoa com opinião.", autor="W. Edwards Deming"),
        BlocoEstatistica(
            tipo="estatistica",
            valor_destaque="85%",
            percentual_barra=85,
            titulo="Redução de Latência",
            descricao="Ganho médio após particionamento e Z-Ordering.",
        ),
        BlocoCodigoDarcula(
            tipo="codigo_darcula",
            linguagem="python",
            cabecalho="PySpark Job",
            codigo='df = spark.read.table("bronze.pedidos")',
        ),
        BlocoCodigoInterativo(
            tipo="codigo_interativo",
            titulo="Simulador de Filtro",
            instrucoes="Teste o filtro interativo abaixo.",
            html="<button>Filtrar</button>",
            css="button { color: cyan; }",
            js="console.log('ok');",
            usar_mcp_codepen=False,
        ),
        BlocoDiagramaMermaid(
            tipo="diagrama_mermaid",
            titulo="Fluxo de Ingestão",
            codigo_mermaid="graph LR; A-->B;",
            legenda="Pipeline assíncrono",
        ),
        BlocoDiagramaPlantUML(
            tipo="diagrama_plantuml",
            titulo="Diagrama de Classes",
            codigo_plantuml="class Pedido",
            legenda="Domínio principal",
        ),
        BlocoGrafico(
            tipo="grafico",
            subtipo="barras",
            titulo="Crescimento de Dados",
            categorias=["2024", "2025"],
            series=[SerieGrafico(nome="ZB", valores=[147, 181])],
            fonte="IDC, 2025",
        ),
        BlocoQuiz(
            tipo="quiz",
            pergunta="Qual camada armazena dados brutos imutáveis?",
            alternativas=["Bronze", "Silver", "Gold"],
        ),
        BlocoResumo(tipo="resumo", topicos=["Medalhão organiza qualidade", "ELT aproveita computação em nuvem"]),
    ]

    html_final = sanitize_ava_html(await templates.render_apostila_completa_async(blocos))
    audit = audit_ava_html(html_final)

    assert audit["valido"] is True, f"Problemas encontrados: {audit['problemas']}"
    assert "codepen.io/embed" not in html_final
    assert "srcdoc=" in html_final
    assert "https://cdn.exemplo.com/mermaid/diagrama.png" in html_final
    assert "https://cdn.exemplo.com/plantuml/diagrama.png" in html_final
    assert "https://cdn.exemplo.com/charts/grafico.png" in html_final


@pytest.mark.asyncio
async def test_interactive_code_uses_codepen_embed_when_pen_id_present():
    bloco = BlocoCodigoInterativo(
        tipo="codigo_interativo",
        titulo="Flexbox Playground",
        instrucoes="Altere o alinhamento",
        pen_id="JKL99887",
    )
    html_out = await templates.render_componente_async(bloco)
    assert "https://codepen.io/embed/JKL99887?default-tab=&editable=true&theme-id=dark" in html_out
    assert "srcdoc=" not in html_out


@pytest.mark.asyncio
async def test_single_level_pyramid_does_not_divide_by_zero():
    bloco = BlocoPiramide(
        tipo="piramide",
        niveis=[NivelPiramide(icone="🏔️", rotulo="Topo Único")],
    )
    html_out = await templates.render_componente_async(bloco)
    assert "Topo Único" in html_out
