from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field


class BlocoTexto(BaseModel):
    tipo: Literal["titulo_h1", "subtitulo_h2", "paragrafo"]
    conteudo: str = Field(..., description="Texto ou HTML inline seguro (ex: <strong>, <code>).")


class BlocoObjetivos(BaseModel):
    tipo: Literal["objetivos"]
    titulo: str = "Ao final desta aula você será capaz de:"
    itens: list[str] = Field(..., min_length=2, max_length=6)


class BlocoCallout(BaseModel):
    tipo: Literal["dica", "alerta", "exemplo", "contraexemplo", "desafio"]
    titulo: str | None = None
    conteudo: str


class BlocoCitacao(BaseModel):
    tipo: Literal["citacao"]
    texto: str
    autor: str


class BlocoCodigoDarcula(BaseModel):
    tipo: Literal["codigo_darcula"]
    linguagem: str = Field(..., description="Ex: python, sql, javascript, bash, yaml, java, csharp")
    cabecalho: str = "Terminal / IDE"
    codigo: str


class BlocoCodigoInterativo(BaseModel):
    tipo: Literal["codigo_interativo"]
    titulo: str
    instrucoes: str
    pen_id: str | None = Field(
        default=None,
        description="Se informado, incorpora diretamente o Pen existente no CodePen 2.0.",
    )
    html: str = Field(default="", description="Código /index.html do laboratório")
    css: str = Field(default="", description="Código /style.css do laboratório")
    js: str = Field(default="", description="Código /script.js do laboratório")
    altura_px: int = Field(default=420, ge=250, le=900)
    usar_mcp_codepen: bool = Field(
        default=True,
        description="Tenta publicar no CodePen via MCP Bridge quando pen_id não for enviado.",
    )


class BlocoDiagramaMermaid(BaseModel):
    tipo: Literal["diagrama_mermaid"]
    titulo: str
    codigo_mermaid: str
    legenda: str | None = None
    formato: Literal["png", "svg"] = "png"


class BlocoDiagramaPlantUML(BaseModel):
    tipo: Literal["diagrama_plantuml"]
    titulo: str
    codigo_plantuml: str
    legenda: str | None = None
    formato: Literal["png", "svg"] = "png"


class SerieGrafico(BaseModel):
    nome: str
    valores: list[float]
    cor: str | None = None


class BlocoGrafico(BaseModel):
    tipo: Literal["grafico"]
    subtipo: Literal["barras", "barras_horizontais", "linhas", "pizza", "area"]
    titulo: str
    subtitulo: str | None = None
    categorias: list[str]
    series: list[SerieGrafico]
    unidade: str = ""
    fonte: str = Field(..., description="Fonte verificada e ano (ex: IDC / Statista, 2025)")


class BlocoPassoAPasso(BaseModel):
    tipo: Literal["passo_a_passo"]
    passos: list[str] = Field(..., min_length=2)


class CardGrid(BaseModel):
    icone: str = Field(default="📘", description="Emoji ou código <svg> inline com width e height")
    titulo: str
    descricao: str
    is_codigo: bool = False


class BlocoGrid(BaseModel):
    tipo: Literal["grid_2_colunas", "grid_4_colunas"]
    cards: list[CardGrid]


class NivelPiramide(BaseModel):
    icone: str = "🔹"
    rotulo: str
    cor_fundo: str = "#2563eb"


class BlocoPiramide(BaseModel):
    tipo: Literal["piramide"]
    niveis: list[NivelPiramide] = Field(..., description="Ordenados do topo para a base")


class EtapaCircular(BaseModel):
    icone: str
    rotulo: str
    cor_fundo: str = "#2563eb"


class BlocoFluxoCircular(BaseModel):
    tipo: Literal["fluxo_circular"]
    etapas: list[EtapaCircular] = Field(..., min_length=4, max_length=4)


class BlocoEstatistica(BaseModel):
    tipo: Literal["estatistica"]
    categoria: str = "Indicador"
    valor_destaque: str
    percentual_barra: int = Field(default=100, ge=0, le=100)
    titulo: str
    descricao: str


class BlocoQuiz(BaseModel):
    tipo: Literal["quiz"]
    pergunta: str
    alternativas: list[str] = Field(..., min_length=2, max_length=5)


class BlocoResumo(BaseModel):
    tipo: Literal["resumo"]
    topicos: list[str]


BlocoApostila = Annotated[
    Union[
        BlocoTexto,
        BlocoObjetivos,
        BlocoCallout,
        BlocoCitacao,
        BlocoCodigoDarcula,
        BlocoCodigoInterativo,
        BlocoDiagramaMermaid,
        BlocoDiagramaPlantUML,
        BlocoGrafico,
        BlocoPassoAPasso,
        BlocoGrid,
        BlocoPiramide,
        BlocoFluxoCircular,
        BlocoEstatistica,
        BlocoQuiz,
        BlocoResumo,
    ],
    Field(discriminator="tipo"),
]
