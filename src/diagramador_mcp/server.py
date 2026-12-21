import hmac
import logging
import hashlib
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
from starlette.responses import FileResponse, JSONResponse, Response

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


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


_host = _env("HOST", "0.0.0.0")
_port = int(_env("PORT", "8000"))
_stateless_http = _env("MCP_STATELESS_HTTP", "true").lower() in ("1", "true", "yes", "on")
_json_response = _env("MCP_JSON_RESPONSE", "true").lower() in ("1", "true", "yes", "on")

mcp = FastMCP(
    name="diagramador-ava",
    instructions=(
        "Servidor MCP de diagramação educacional para AVAs (Moodle/Canvas). "
        "Gera componentes HTML com CSS 100% inline em dark mode, compila e hospeda "
        "diagramas Mermaid e PlantUML, renderiza gráficos analíticos, gera blocos Darcula "
        "e integra laboratórios interativos no CodePen 2.0."
    ),
    host=_host,
    port=_port,
    stateless_http=_stateless_http,
    json_response=_json_response,
)


def _configure_transport_security() -> None:
    ts = getattr(mcp.settings, "transport_security", None)
    raw_hosts = _env("MCP_ALLOWED_HOSTS")
    raw_origins = _env("MCP_ALLOWED_ORIGINS")

    if ts is None:
        if raw_hosts:
            from mcp.server.transport_security import TransportSecuritySettings

            kwargs: dict[str, object] = {
                "enable_dns_rebinding_protection": True,
                "allowed_hosts": [h.strip() for h in raw_hosts.split(",") if h.strip()],
            }
            if raw_origins:
                kwargs["allowed_origins"] = [
                    o.strip() for o in raw_origins.split(",") if o.strip()
                ]
            mcp.settings.transport_security = TransportSecuritySettings(**kwargs)
        return
    if raw_hosts:
        updates: dict[str, object] = {
            "enable_dns_rebinding_protection": True,
            "allowed_hosts": [h.strip() for h in raw_hosts.split(",") if h.strip()],
        }
        if raw_origins:
            updates["allowed_origins"] = [
                o.strip() for o in raw_origins.split(",") if o.strip()
            ]
    else:
        updates = {"enable_dns_rebinding_protection": False}

    if hasattr(ts, "model_copy"):
        mcp.settings.transport_security = ts.model_copy(update=updates)
    else:
        for key, value in updates.items():
            setattr(ts, key, value)


_configure_transport_security()

ASSET_FILENAME_RE = re.compile(r"^[a-f0-9]{64}\.(?:png|svg)$")


@mcp.custom_route("/", methods=["GET", "HEAD"])
async def root_health(request: Request) -> Response:
    """Health check HTTP na raiz para proxies e plataformas de deploy."""
    return JSONResponse(
        {"status": "ok", "service": "diagramador-mcp", "mcp_endpoint": "/mcp"}
    )


@mcp.custom_route("/health", methods=["GET", "HEAD"])
async def health_check(request: Request) -> Response:
    """Health check HTTP para monitoramento e plataformas de deploy."""
    return JSONResponse(
        {"status": "ok", "service": "diagramador-mcp", "mcp_endpoint": "/mcp"}
    )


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


_logger = logging.getLogger("diagramador_mcp")


class BearerAuthMiddleware:
    """Protege endpoints MCP HTTP com Bearer token ou X-API-Key em tempo constante."""

    def __init__(
        self,
        app,
        api_key: str,
        protected_prefixes: tuple[str, ...] = ("/mcp", "/sse", "/messages"),
    ) -> None:
        self.app = app
        self.api_key = api_key.encode("utf-8")
        self.protected_prefixes = protected_prefixes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "").upper()
        is_protected = any(
            path == prefix or path.startswith(prefix + "/")
            for prefix in self.protected_prefixes
        )
        if not is_protected or method == "OPTIONS":
            await self.app(scope, receive, send)
            return

        auth_values: list[str] = []
        api_key_values: list[str] = []
        for header_name, header_val in scope.get("headers", []):
            key_lower = header_name.lower()
            if key_lower == b"authorization":
                auth_values.append(header_val.decode("latin-1").strip())
            elif key_lower == b"x-api-key":
                api_key_values.append(header_val.decode("latin-1").strip())

        token = ""
        if len(auth_values) == 1 and auth_values[0].lower().startswith("bearer "):
            token = auth_values[0][7:].strip()
        elif len(auth_values) == 0 and len(api_key_values) == 1:
            token = api_key_values[0]

        if not token or not hmac.compare_digest(token.encode("utf-8"), self.api_key):
            response = JSONResponse(
                {"error": "unauthorized", "message": "Token inválido ou ausente."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


def _build_oauth_settings(api_key_fallback: str):
    oauth_enabled = _env("MCP_OAUTH_ENABLED", "false").lower() in ("1", "true", "yes", "on")
    if not oauth_enabled:
        return None

    from diagramador_mcp.config import PUBLIC_BASE_URL
    from diagramador_mcp.oauth import OAuthSettings

    admin_password = _env("OAUTH_ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("MCP_OAUTH_ENABLED=true exige OAUTH_ADMIN_PASSWORD definida.")

    raw_signing = _env("OAUTH_SIGNING_KEY")
    signing_key = (
        raw_signing.encode("utf-8")
        if raw_signing
        else hashlib.sha256(f"diagramador-oauth:{admin_password}".encode("utf-8")).digest()
    )

    static_redirects = tuple(
        u.strip() for u in _env("OAUTH_REDIRECT_URIS").split(",") if u.strip()
    )
    return OAuthSettings(
        public_base_url=_env("PUBLIC_BASE_URL", PUBLIC_BASE_URL).rstrip("/"),
        admin_password=admin_password,
        signing_key=signing_key,
        api_key_fallback=api_key_fallback,
        static_client_id=_env("OAUTH_CLIENT_ID"),
        static_client_secret=_env("OAUTH_CLIENT_SECRET"),
        static_redirect_uris=static_redirects,
    )


def _run_http_app(app, host: str, port: int, api_key: str, oauth_settings) -> None:
    import uvicorn

    if oauth_settings is not None:
        from diagramador_mcp.oauth import OAuthMCPApp

        wrapped = OAuthMCPApp(app, oauth_settings)
    else:
        wrapped = BearerAuthMiddleware(app, api_key=api_key)

    uvicorn.run(
        wrapped,
        host=host,
        port=port,
        log_level=_env("LOG_LEVEL", "info").lower(),
    )


def main() -> None:
    transport = _env("MCP_TRANSPORT", "stdio").lower()
    if transport in ("streamable-http", "http", "sse"):
        mcp.settings.host = _env("HOST", _host)
        mcp.settings.port = int(_env("PORT", str(_port)))
        api_key = _env("MCP_API_KEY")
        oauth_settings = _build_oauth_settings(api_key)
        require_auth = _env("MCP_REQUIRE_AUTH", "false").lower() in ("1", "true", "yes", "on")

        if require_auth and not (oauth_settings or api_key):
            raise RuntimeError(
                "MCP_REQUIRE_AUTH=true exige MCP_OAUTH_ENABLED=true ou MCP_API_KEY definida."
            )

        app_factory = mcp.sse_app if transport == "sse" else mcp.streamable_http_app
        if oauth_settings is not None or api_key:
            _run_http_app(app_factory(), mcp.settings.host, mcp.settings.port, api_key, oauth_settings)
        else:
            _logger.warning("Endpoints MCP HTTP estão sem autenticação.")
            mcp.run(transport="sse" if transport == "sse" else "streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
