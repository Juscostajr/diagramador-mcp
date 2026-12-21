"""Camada ASGI OAuth 2.1 mínima e stateless para servidores MCP (uso pessoal)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import html
import json
import secrets
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, parse_qsl, unquote_plus, urlencode, urlsplit, urlunsplit

from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

ACCESS_TOKEN_TTL = 3600          # 1 hora
REFRESH_TOKEN_TTL = 60 * 60 * 24 * 30  # 30 dias
AUTH_CODE_TTL = 120              # 2 minutos
TX_TTL = 600                     # 10 minutos para concluir a tela de login
MAX_BODY_BYTES = 65536

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type, X-API-Key, Mcp-Session-Id",
}


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def _sign_blob(prefix: str, payload: dict, key: bytes) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    body = _b64u_encode(raw)
    sig = hmac.new(key, f"{prefix}.{body}".encode("ascii"), hashlib.sha256).digest()
    return f"{prefix}.{body}.{_b64u_encode(sig)}"


def _verify_blob(token: str, prefix: str, key: bytes) -> dict | None:
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != prefix:
        return None
    _, body, sig = parts
    expected = _b64u_encode(
        hmac.new(key, f"{prefix}.{body}".encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(_b64u_decode(body).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    exp = payload.get("exp")
    if exp is not None and int(time.time()) > int(exp):
        return None
    return payload


def _is_valid_redirect_uri(uri: str) -> bool:
    if not isinstance(uri, str) or not uri or len(uri) > 512:
        return False
    parts = urlsplit(uri)
    if parts.fragment or not parts.netloc:
        return False
    if parts.scheme == "https":
        return True
    if parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1", "::1"):
        return True
    return False


def _append_query(url: str, params: dict[str, str]) -> str:
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    for k, v in params.items():
        if v is not None:
            query.append((k, v))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


async def _read_body(receive, max_bytes: int = MAX_BODY_BYTES) -> bytes | None:
    chunks: list[bytes] = []
    total = 0
    while True:
        message = await receive()
        if message["type"] != "http.request":
            break
        chunk = message.get("body", b"")
        total += len(chunk)
        if total > max_bytes:
            return None
        chunks.append(chunk)
        if not message.get("more_body", False):
            break
    return b"".join(chunks)


def _headers_dict(scope) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in scope.get("headers", []):
        lk = k.decode("latin-1").lower()
        val = v.decode("latin-1")
        out[lk] = f"{out[lk]}, {val}" if lk in out else val
    return out


def _extract_client_credentials(headers: dict[str, str], form: dict[str, str]) -> tuple[str, str]:
    auth = headers.get("authorization", "").strip()
    if auth.lower().startswith("basic "):
        try:
            decoded = base64.b64decode(auth[6:].strip()).decode("utf-8")
            cid, csec = decoded.split(":", 1)
            return unquote_plus(cid), unquote_plus(csec)
        except Exception:
            return "", ""
    return form.get("client_id", "").strip(), form.get("client_secret", "")


def _render_consent_page(
    tx: str,
    client_name: str,
    redirect_uri: str,
    scope: str,
    error: str = "",
) -> str:
    dest = urlsplit(redirect_uri)
    dest_host = dest.netloc or redirect_uri
    error_html = (
        f'<div style="background:#3f1d1d;border:1px solid #ef4444;color:#fecaca;'
        f'padding:10px 12px;border-radius:8px;font-size:14px;margin-bottom:14px;">'
        f'{html.escape(error)}</div>'
        if error
        else ""
    )
    return (
        "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Autorizar acesso — diagramador-mcp</title></head>"
        "<body style=\"margin:0;min-height:100vh;display:flex;align-items:center;"
        "justify-content:center;background:#0f172a;color:#f8fafc;"
        "font-family:'Segoe UI',Tahoma,sans-serif;padding:20px;\">"
        "<form method='post' action='/oauth/authorize' "
        "style='width:100%;max-width:440px;background:#1e293b;border:1px solid #334155;"
        "border-radius:14px;padding:28px;box-shadow:0 12px 32px rgba(0,0,0,0.45);'>"
        "<div style='color:#38bdf8;font-size:12px;font-weight:700;letter-spacing:1px;"
        "text-transform:uppercase;margin-bottom:6px;'>OAuth 2.1 • MCP</div>"
        "<h1 style='font-size:22px;margin:0 0 12px 0;'>Autorizar diagramador-mcp</h1>"
        f"<p style='color:#cbd5e1;font-size:14px;line-height:1.5;margin:0 0 14px 0;'>"
        f"O cliente <strong>{html.escape(client_name)}</strong> solicita acesso "
        f"com escopo <code>{html.escape(scope)}</code>.</p>"
        "<div style='background:#0f172a;border:1px solid #334155;border-radius:8px;"
        "padding:10px 12px;font-size:12px;color:#94a3b8;margin-bottom:16px;word-break:break-all;'>"
        f"Destino do redirecionamento: <strong style='color:#e2e8f0;'>{html.escape(dest_host)}</strong><br>"
        f"{html.escape(redirect_uri)}</div>"
        f"{error_html}"
        f"<input type='hidden' name='tx' value='{html.escape(tx, quote=True)}'>"
        "<label style='display:block;font-size:13px;color:#cbd5e1;margin-bottom:6px;' for='pw'>"
        "Senha de administrador</label>"
        "<input id='pw' name='password' type='password' required autofocus "
        "style='width:100%;box-sizing:border-box;padding:11px 12px;border-radius:8px;"
        "border:1px solid #475569;background:#0f172a;color:#f8fafc;font-size:15px;"
        "margin-bottom:18px;'>"
        "<div style='display:flex;gap:10px;'>"
        "<button type='submit' name='action' value='approve' "
        "style='flex:1;background:#2563eb;color:#ffffff;border:none;padding:11px;"
        "border-radius:8px;font-weight:700;cursor:pointer;font-size:14px;'>Autorizar</button>"
        "<button type='submit' name='action' value='deny' formnovalidate "
        "style='background:#334155;color:#e2e8f0;border:none;padding:11px 16px;"
        "border-radius:8px;font-weight:600;cursor:pointer;font-size:14px;'>Recusar</button>"
        "</div></form></body></html>"
    )


@dataclass(frozen=True)
class OAuthSettings:
    public_base_url: str
    admin_password: str
    signing_key: bytes
    api_key_fallback: str = ""
    static_client_id: str = ""
    static_client_secret: str = ""
    static_redirect_uris: tuple[str, ...] = ()
    scope: str = "mcp"


class OAuthMCPApp:
    """Envolve a app Starlette do FastMCP com endpoints OAuth 2.1 e validação Bearer."""

    def __init__(
        self,
        app,
        settings: OAuthSettings,
        protected_prefixes: tuple[str, ...] = ("/mcp", "/sse", "/messages"),
    ) -> None:
        self.app = app
        self.settings = settings
        self.base_url = settings.public_base_url.rstrip("/")
        self.protected_prefixes = protected_prefixes
        self._used_codes: dict[str, int] = {}

    def _derive_client_secret(self, client_id: str) -> str:
        return _b64u_encode(
            hmac.new(
                self.settings.signing_key,
                f"csec:{client_id}".encode("utf-8"),
                hashlib.sha256,
            ).digest()
        )

    def _load_client(self, client_id: str) -> dict | None:
        if not client_id:
            return None
        if client_id.startswith("cid."):
            data = _verify_blob(client_id, "cid", self.settings.signing_key)
            if not data:
                return None
            auth_method = str(data.get("m", "client_secret_post"))
            return {
                "client_id": client_id,
                "redirect_uris": list(data.get("r", [])),
                "client_name": str(data.get("n", "Cliente MCP")),
                "auth_method": auth_method,
                "client_secret": (
                    "" if auth_method == "none" else self._derive_client_secret(client_id)
                ),
            }
        if self.settings.static_client_id and hmac.compare_digest(
            client_id.encode("utf-8"),
            self.settings.static_client_id.encode("utf-8"),
        ):
            return {
                "client_id": self.settings.static_client_id,
                "redirect_uris": list(self.settings.static_redirect_uris),
                "client_name": "Cliente MCP pré-registrado",
                "auth_method": "client_secret_post" if self.settings.static_client_secret else "none",
                "client_secret": self.settings.static_client_secret,
            }
        return None

    def _is_redirect_allowed(self, client: dict, redirect_uri: str) -> bool:
        if not _is_valid_redirect_uri(redirect_uri):
            return False
        allowed = client.get("redirect_uris", [])
        if allowed:
            return redirect_uri in allowed
        return False

    def _prune_used_codes(self) -> None:
        now = int(time.time())
        expired = [k for k, exp in self._used_codes.items() if exp < now]
        for k in expired:
            self._used_codes.pop(k, None)

    def _issue_tokens(self, client_id: str, scope: str) -> dict:
        now = int(time.time())
        access = _sign_blob(
            "at",
            {
                "sub": "owner",
                "cid": client_id,
                "sc": scope,
                "iss": self.base_url,
                "aud": f"{self.base_url}/mcp",
                "iat": now,
                "exp": now + ACCESS_TOKEN_TTL,
            },
            self.settings.signing_key,
        )
        refresh = _sign_blob(
            "rt",
            {
                "sub": "owner",
                "cid": client_id,
                "sc": scope,
                "jti": secrets.token_urlsafe(12),
                "iat": now,
                "exp": now + REFRESH_TOKEN_TTL,
            },
            self.settings.signing_key,
        )
        return {
            "access_token": access,
            "token_type": "Bearer",
            "expires_in": ACCESS_TOKEN_TTL,
            "refresh_token": refresh,
            "scope": scope,
        }

    def _oauth_error(self, error: str, description: str, status: int = 400) -> JSONResponse:
        headers = {**CORS_HEADERS, "Cache-Control": "no-store", "Pragma": "no-cache"}
        return JSONResponse(
            {"error": error, "error_description": description},
            status_code=status,
            headers=headers,
        )

    def _unauthorized_mcp(self, resource_path: str = "/mcp") -> JSONResponse:
        prefix = "/sse" if resource_path.startswith("/sse") else "/mcp"
        metadata_url = f"{self.base_url}/.well-known/oauth-protected-resource{prefix}"
        return JSONResponse(
            {"error": "unauthorized", "message": "Autenticação OAuth 2.1 necessária."},
            status_code=401,
            headers={
                "WWW-Authenticate": (
                    f'Bearer resource_metadata="{metadata_url}", scope="{self.settings.scope}"'
                ),
                **CORS_HEADERS,
            },
        )

    async def _handle_protected_resource_metadata(self, path: str) -> Response:
        resource_path = "/sse" if path.endswith("/sse") else "/mcp"
        body = {
            "resource": f"{self.base_url}{resource_path}",
            "authorization_servers": [self.base_url],
            "bearer_methods_supported": ["header"],
            "scopes_supported": [self.settings.scope],
        }
        return JSONResponse(body, headers=CORS_HEADERS)

    async def _handle_auth_server_metadata(self) -> Response:
        body = {
            "issuer": self.base_url,
            "authorization_endpoint": f"{self.base_url}/oauth/authorize",
            "token_endpoint": f"{self.base_url}/oauth/token",
            "registration_endpoint": f"{self.base_url}/oauth/register",
            "response_types_supported": ["code"],
            "response_modes_supported": ["query"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": [
                "none",
                "client_secret_post",
                "client_secret_basic",
            ],
            "scopes_supported": [self.settings.scope],
        }
        return JSONResponse(body, headers=CORS_HEADERS)

    async def _handle_register(self, receive) -> Response:
        raw = await _read_body(receive)
        if raw is None:
            return self._oauth_error("invalid_client_metadata", "Payload excede o limite.", 413)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._oauth_error("invalid_client_metadata", "JSON inválido.")
        if not isinstance(data, dict):
            return self._oauth_error("invalid_client_metadata", "Objeto JSON esperado.")

        redirect_uris = data.get("redirect_uris")
        if (
            not isinstance(redirect_uris, list)
            or not redirect_uris
            or len(redirect_uris) > 10
            or not all(_is_valid_redirect_uri(u) for u in redirect_uris)
        ):
            return self._oauth_error(
                "invalid_redirect_uri",
                "Informe de 1 a 10 redirect_uris válidas (https ou localhost).",
            )

        auth_method = str(data.get("token_endpoint_auth_method") or "client_secret_post")
        if auth_method not in ("none", "client_secret_post", "client_secret_basic"):
            return self._oauth_error(
                "invalid_client_metadata",
                "token_endpoint_auth_method não suportado.",
            )

        client_name = str(data.get("client_name") or "Cliente MCP").strip()[:80]
        now = int(time.time())
        client_id = _sign_blob(
            "cid",
            {"r": redirect_uris, "n": client_name, "m": auth_method, "iat": now},
            self.settings.signing_key,
        )
        resp_body: dict = {
            "client_id": client_id,
            "client_id_issued_at": now,
            "client_name": client_name,
            "redirect_uris": redirect_uris,
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": auth_method,
            "scope": self.settings.scope,
        }
        if auth_method != "none":
            resp_body["client_secret"] = self._derive_client_secret(client_id)
            resp_body["client_secret_expires_at"] = 0

        return JSONResponse(
            resp_body,
            status_code=201,
            headers={**CORS_HEADERS, "Cache-Control": "no-store"},
        )

    async def _handle_authorize_get(self, scope) -> Response:
        params = {
            k: v[0]
            for k, v in parse_qs(
                scope.get("query_string", b"").decode("utf-8"),
                keep_blank_values=True,
            ).items()
        }
        if params.get("response_type") != "code":
            return self._oauth_error("unsupported_response_type", "Use response_type=code.")

        client = self._load_client(params.get("client_id", ""))
        if not client:
            return self._oauth_error("invalid_client", "client_id desconhecido ou inválido.")

        redirect_uri = params.get("redirect_uri", "")
        if not self._is_redirect_allowed(client, redirect_uri):
            return self._oauth_error("invalid_redirect_uri", "redirect_uri não autorizada.")

        code_challenge = params.get("code_challenge", "")
        cc_method = params.get("code_challenge_method", "")
        if not code_challenge or cc_method != "S256":
            return self._oauth_error("invalid_request", "PKCE S256 é obrigatório.")

        req_scope = params.get("scope", "").strip() or self.settings.scope
        tx = _sign_blob(
            "tx",
            {
                "cid": client["client_id"],
                "cn": client["client_name"],
                "ru": redirect_uri,
                "cc": code_challenge,
                "st": params.get("state", ""),
                "sc": req_scope,
                "exp": int(time.time()) + TX_TTL,
            },
            self.settings.signing_key,
        )
        return HTMLResponse(
            _render_consent_page(tx, client["client_name"], redirect_uri, req_scope),
            headers={"Cache-Control": "no-store"},
        )

    async def _handle_authorize_post(self, receive) -> Response:
        raw = await _read_body(receive)
        if raw is None:
            return self._oauth_error("invalid_request", "Corpo da requisição excede o limite.", 413)
        form = {
            k: v[0]
            for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()
        }
        tx_data = _verify_blob(form.get("tx", ""), "tx", self.settings.signing_key)
        if not tx_data:
            return HTMLResponse(
                "<h3>Sessão de autorização expirada ou inválida. Reinicie a conexão no cliente MCP.</h3>",
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )

        redirect_uri = tx_data["ru"]
        state = tx_data.get("st", "")
        if form.get("action") == "deny":
            target = _append_query(
                redirect_uri,
                {"error": "access_denied", **({"state": state} if state else {})},
            )
            return RedirectResponse(target, status_code=302, headers={"Cache-Control": "no-store"})

        password = form.get("password", "")
        if not hmac.compare_digest(
            password.encode("utf-8"),
            self.settings.admin_password.encode("utf-8"),
        ):
            await asyncio.sleep(0.5)
            fresh_tx = _sign_blob(
                "tx",
                {**tx_data, "exp": int(time.time()) + TX_TTL},
                self.settings.signing_key,
            )
            return HTMLResponse(
                _render_consent_page(
                    fresh_tx,
                    tx_data.get("cn", "Cliente MCP"),
                    redirect_uri,
                    tx_data.get("sc", self.settings.scope),
                    error="Senha inválida. Tente novamente.",
                ),
                status_code=401,
                headers={"Cache-Control": "no-store"},
            )

        code = _sign_blob(
            "ac",
            {
                "cid": tx_data["cid"],
                "ru": redirect_uri,
                "cc": tx_data["cc"],
                "sc": tx_data.get("sc", self.settings.scope),
                "jti": secrets.token_urlsafe(12),
                "exp": int(time.time()) + AUTH_CODE_TTL,
            },
            self.settings.signing_key,
        )
        target = _append_query(
            redirect_uri,
            {"code": code, **({"state": state} if state else {})},
        )
        return RedirectResponse(target, status_code=302, headers={"Cache-Control": "no-store"})

    async def _handle_token(self, scope, receive) -> Response:
        raw = await _read_body(receive)
        if raw is None:
            return self._oauth_error("invalid_request", "Corpo excede o limite.", 413)
        form = {
            k: v[0]
            for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()
        }
        headers = _headers_dict(scope)
        client_id, client_secret = _extract_client_credentials(headers, form)
        client = self._load_client(client_id)
        if not client:
            return self._oauth_error("invalid_client", "Cliente desconhecido ou inválido.", 401)

        if client["client_secret"]:
            if not hmac.compare_digest(
                client_secret.encode("utf-8"),
                client["client_secret"].encode("utf-8"),
            ):
                return self._oauth_error("invalid_client", "Credenciais do cliente inválidas.", 401)

        grant_type = form.get("grant_type", "")
        if grant_type == "authorization_code":
            code_raw = form.get("code", "")
            code = _verify_blob(code_raw, "ac", self.settings.signing_key)
            if not code:
                return self._oauth_error("invalid_grant", "Código inválido ou expirado.")

            self._prune_used_codes()
            jti = str(code.get("jti", ""))
            if not jti or jti in self._used_codes:
                return self._oauth_error("invalid_grant", "Código já utilizado.")

            if code.get("cid") != client["client_id"]:
                return self._oauth_error("invalid_grant", "Código não pertence a este cliente.")

            if form.get("redirect_uri", "") != code.get("ru", ""):
                return self._oauth_error("invalid_grant", "redirect_uri divergente.")

            verifier = form.get("code_verifier", "")
            if not verifier:
                return self._oauth_error("invalid_grant", "code_verifier ausente.")
            try:
                computed = _b64u_encode(hashlib.sha256(verifier.encode("ascii")).digest())
            except UnicodeEncodeError:
                return self._oauth_error("invalid_grant", "code_verifier inválido.")
            if not hmac.compare_digest(computed, str(code.get("cc", ""))):
                return self._oauth_error("invalid_grant", "Falha na verificação PKCE.")

            self._used_codes[jti] = int(code["exp"])
            tokens = self._issue_tokens(client["client_id"], str(code.get("sc", self.settings.scope)))
            return JSONResponse(
                tokens,
                headers={**CORS_HEADERS, "Cache-Control": "no-store", "Pragma": "no-cache"},
            )

        if grant_type == "refresh_token":
            rt = _verify_blob(form.get("refresh_token", ""), "rt", self.settings.signing_key)
            if not rt or rt.get("cid") != client["client_id"]:
                return self._oauth_error("invalid_grant", "refresh_token inválido ou expirado.")
            tokens = self._issue_tokens(client["client_id"], str(rt.get("sc", self.settings.scope)))
            return JSONResponse(
                tokens,
                headers={**CORS_HEADERS, "Cache-Control": "no-store", "Pragma": "no-cache"},
            )

        return self._oauth_error("unsupported_grant_type", "grant_type não suportado.")

    def _is_token_valid(self, scope) -> bool:
        headers = _headers_dict(scope)
        auth = headers.get("authorization", "").strip()
        if not auth.lower().startswith("bearer "):
            return False
        token = auth[7:].strip()
        if not token:
            return False

        claims = _verify_blob(token, "at", self.settings.signing_key)
        if claims and claims.get("iss") == self.base_url:
            return True

        fallback = self.settings.api_key_fallback
        if fallback and hmac.compare_digest(token.encode("utf-8"), fallback.encode("utf-8")):
            return True

        return False

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "GET").upper()

        if method == "OPTIONS" and (
            path.startswith("/.well-known/oauth-") or path.startswith("/oauth/")
        ):
            await Response(status_code=204, headers=CORS_HEADERS)(scope, receive, send)
            return

        if method == "GET" and path in (
            "/.well-known/oauth-protected-resource",
            "/.well-known/oauth-protected-resource/mcp",
            "/.well-known/oauth-protected-resource/sse",
        ):
            await (await self._handle_protected_resource_metadata(path))(scope, receive, send)
            return

        if method == "GET" and path == "/.well-known/oauth-authorization-server":
            await (await self._handle_auth_server_metadata())(scope, receive, send)
            return

        if path == "/oauth/register" and method == "POST":
            await (await self._handle_register(receive))(scope, receive, send)
            return

        if path == "/oauth/authorize" and method == "GET":
            await (await self._handle_authorize_get(scope))(scope, receive, send)
            return

        if path == "/oauth/authorize" and method == "POST":
            await (await self._handle_authorize_post(receive))(scope, receive, send)
            return

        if path == "/oauth/token" and method == "POST":
            await (await self._handle_token(scope, receive))(scope, receive, send)
            return

        is_protected = any(
            path == prefix or path.startswith(prefix + "/")
            for prefix in self.protected_prefixes
        )
        if is_protected and method != "OPTIONS":
            if not self._is_token_valid(scope):
                await self._unauthorized_mcp(path)(scope, receive, send)
                return

        await self.app(scope, receive, send)
