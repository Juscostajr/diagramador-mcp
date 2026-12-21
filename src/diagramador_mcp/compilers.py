import hashlib
import io
import os
import tempfile
from pathlib import Path
import httpx
try:
    _mpl_dir = Path(tempfile.gettempdir()) / "diagramador_mplconfig"
    _mpl_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))
except OSError:
    pass
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .config import KROKI_BASE_URL
from .schemas import BlocoGrafico
from .storage import host_compiled_asset

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Liberation Sans", "Arial"]

MERMAID_DARK_INIT = (
    "%%{init: {'theme': 'dark', 'themeVariables': {"
    "'background': '#0f172a', 'primaryColor': '#1e293b', 'primaryTextColor': '#f8fafc', "
    "'primaryBorderColor': '#38bdf8', 'lineColor': '#94a3b8', "
    "'secondaryColor': '#172554', 'tertiaryColor': '#0f172a'}}}%%\n"
)

PLANTUML_DARK_SKIN = (
    "!theme cyborg\n"
    "skinparam backgroundColor #0f172a\n"
    "skinparam roundcorner 10\n"
    "skinparam defaultFontName DejaVu Sans\n"
)

CHART_PALETTE = ["#38bdf8", "#4ade80", "#f59e0b", "#a855f7", "#f87171", "#2dd4bf"]


def _hash_payload(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _prepare_mermaid(source: str) -> str:
    cleaned = source.strip()
    if not cleaned.startswith("%%{init:"):
        return MERMAID_DARK_INIT + cleaned
    return cleaned


def _prepare_plantuml(source: str) -> str:
    cleaned = source.strip()
    if not cleaned.startswith("@startuml"):
        cleaned = f"@startuml\n{cleaned}\n@enduml"
    if "!theme" not in cleaned:
        cleaned = cleaned.replace("@startuml", f"@startuml\n{PLANTUML_DARK_SKIN}", 1)
    return cleaned


async def compile_and_host_diagram(
    engine: str,
    source: str,
    formato: str = "png",
) -> str:
    """Compila Mermaid ou PlantUML via Kroki, hospeda o artefato e retorna a URL pública."""
    prepared = _prepare_mermaid(source) if engine == "mermaid" else _prepare_plantuml(source)
    digest = _hash_payload(f"{engine}:{formato}:{prepared}")
    filename = f"{digest}.{formato}"

    url = f"{KROKI_BASE_URL}/{engine}/{formato}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            content=prepared.encode("utf-8"),
            headers={"Content-Type": "text/plain; charset=utf-8"},
        )
        if resp.status_code == 400:
            detalhe = resp.text.strip()[:400]
            raise ValueError(f"Erro de sintaxe {engine.upper()} no compilador Kroki: {detalhe}")
        resp.raise_for_status()
        content = resp.content

    return await host_compiled_asset("diagrams", filename, content)


async def compile_and_host_chart(spec: BlocoGrafico) -> str:
    """Compila gráfico analítico dark-mode em PNG de alta resolução e hospeda via storage."""
    if not spec.series or not spec.categorias:
        raise ValueError("O bloco de gráfico exige ao menos uma categoria e uma série de dados.")

    digest = _hash_payload(spec.model_dump_json())
    filename = f"{digest}.png"

    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=180)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#1e293b")

    categorias = spec.categorias
    x = np.arange(len(categorias))
    n_series = len(spec.series)

    if spec.subtipo == "barras":
        width = 0.72 / max(n_series, 1)
        for idx, serie in enumerate(spec.series):
            cor = serie.cor or CHART_PALETTE[idx % len(CHART_PALETTE)]
            offset = (idx - (n_series - 1) / 2) * width
            bars = ax.bar(
                x + offset,
                serie.valores,
                width=width * 0.9,
                label=serie.nome,
                color=cor,
                zorder=3,
            )
            for bar in bars:
                val = bar.get_height()
                ax.annotate(
                    f"{val:g}{spec.unidade}",
                    xy=(bar.get_x() + bar.get_width() / 2, val),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    color="#f8fafc",
                    fontsize=8.5,
                    fontweight="bold",
                )
        ax.set_xticks(x)
        ax.set_xticklabels(categorias, color="#e2e8f0", fontsize=9.5)

    elif spec.subtipo == "barras_horizontais":
        height = 0.72 / max(n_series, 1)
        for idx, serie in enumerate(spec.series):
            cor = serie.cor or CHART_PALETTE[idx % len(CHART_PALETTE)]
            offset = (idx - (n_series - 1) / 2) * height
            bars = ax.barh(
                x + offset,
                serie.valores,
                height=height * 0.9,
                label=serie.nome,
                color=cor,
                zorder=3,
            )
            for bar in bars:
                val = bar.get_width()
                ax.annotate(
                    f"{val:g}{spec.unidade}",
                    xy=(val, bar.get_y() + bar.get_height() / 2),
                    xytext=(5, 0),
                    textcoords="offset points",
                    ha="left",
                    va="center",
                    color="#f8fafc",
                    fontsize=8.5,
                    fontweight="bold",
                )
        ax.set_yticks(x)
        ax.set_yticklabels(categorias, color="#e2e8f0", fontsize=9.5)
        ax.invert_yaxis()

    elif spec.subtipo in ("linhas", "area"):
        for idx, serie in enumerate(spec.series):
            cor = serie.cor or CHART_PALETTE[idx % len(CHART_PALETTE)]
            ax.plot(
                x,
                serie.valores,
                marker="o",
                linewidth=2.5,
                markersize=6,
                label=serie.nome,
                color=cor,
                zorder=4,
            )
            if spec.subtipo == "area":
                ax.fill_between(x, serie.valores, color=cor, alpha=0.18, zorder=3)
            for xi, yi in zip(x, serie.valores):
                ax.annotate(
                    f"{yi:g}{spec.unidade}",
                    xy=(xi, yi),
                    xytext=(0, 7),
                    textcoords="offset points",
                    ha="center",
                    color="#f8fafc",
                    fontsize=8.5,
                    fontweight="bold",
                )
        ax.set_xticks(x)
        ax.set_xticklabels(categorias, color="#e2e8f0", fontsize=9.5)

    elif spec.subtipo == "pizza":
        serie = spec.series[0]
        cores = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(categorias))]
        _, _, autotexts = ax.pie(
            serie.valores,
            labels=categorias,
            autopct="%1.1f%%",
            startangle=140,
            colors=cores,
            textprops={"color": "#f8fafc", "fontsize": 9.5},
            wedgeprops={"edgecolor": "#0f172a", "linewidth": 2},
        )
        for at in autotexts:
            at.set_color("#0f172a")
            at.set_fontweight("bold")

    if spec.subtipo != "pizza":
        ax.grid(True, linestyle="--", alpha=0.25, color="#94a3b8", zorder=0)
        ax.tick_params(colors="#cbd5e1")
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("bottom", "left"):
            ax.spines[spine].set_color("#334155")
        if n_series > 1:
            legend = ax.legend(facecolor="#0f172a", edgecolor="#334155", fontsize=9)
            for text in legend.get_texts():
                text.set_color("#f8fafc")

    ax.set_title(spec.titulo, color="#38bdf8", fontsize=13, fontweight="bold", pad=14, loc="left")
    if spec.subtitulo:
        fig.text(0.065, 0.90, spec.subtitulo, color="#94a3b8", fontsize=9.5)

    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", facecolor=fig.get_facecolor(), dpi=180)
    plt.close(fig)

    return await host_compiled_asset("charts", filename, buffer.getvalue())