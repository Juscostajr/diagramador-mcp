import json
import re
from mcp import ClientSession

try:
    from mcp.client.streamable_http import streamable_http_client
except ImportError:
    from mcp.client.streamable_http import streamablehttp_client as streamable_http_client

from .config import CODEPEN_MCP_URL


async def criar_pen_via_mcp(
    titulo: str,
    html_code: str,
    css_code: str,
    js_code: str,
) -> str | None:
    """Conecta ao servidor MCP do CodePen, cria um Pen público e retorna o pen_id."""
    if not CODEPEN_MCP_URL:
        return None

    files = [
        {"path": "/index.html", "content": html_code or "<!-- Laboratório AVA -->"},
        {
            "path": "/style.css",
            "content": css_code
            or "body { background: #0f172a; color: #f8fafc; font-family: 'Segoe UI', sans-serif; }",
        },
        {"path": "/script.js", "content": js_code or ""},
    ]

    try:
        async with streamable_http_client(CODEPEN_MCP_URL) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "create_pen",
                    arguments={
                        "title": titulo,
                        "access": "Public",
                        "files": files,
                    },
                )
                raw_text = "\n".join(
                    block.text for block in result.content if getattr(block, "text", None)
                )
                try:
                    data = json.loads(raw_text)
                    if isinstance(data, dict):
                        pen_obj = data.get("pen")
                        if isinstance(pen_obj, dict) and pen_obj.get("id"):
                            return str(pen_obj["id"])
                        for key in ("pen_id", "penId", "id", "slug"):
                            if data.get(key):
                                return str(data[key])
                except json.JSONDecodeError:
                    pass

                match = re.search(
                    r"(?:codepen\.io/[^/]+/pen/|pen_id[\"'\s:=]+)([A-Za-z0-9_-]{5,15})",
                    raw_text,
                )
                if match:
                    return match.group(1)
    except Exception:
        return None

    return None
