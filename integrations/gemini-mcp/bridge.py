"""Authenticated Gemini MCP endpoint for the local Codex Loop runtime."""

import argparse
import json
import os
import re
import secrets
import time
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

import uvicorn
from mcp.server.auth.provider import (
    AccessToken, AuthorizationCode, AuthorizeError, RefreshToken, RegistrationError,
    TokenError, construct_redirect_uri,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import HTMLResponse, JSONResponse

from codex_loop_tools import register_codex_loop

SCOPE = "codex-loop"
ACCESS_TTL = 3600
CODE_TTL = 300


def allowed_callback(uri: str) -> bool:
    url = urlsplit(uri)
    return (
        url.scheme == "https"
        and url.netloc in {
            "oauth-redirect.googleusercontent.com",
            "oauth-redirect-sandbox.googleusercontent.com",
            "oauth-redirect-test.googleusercontent.com",
        }
        and re.fullmatch(r"/[ra]/[a-zA-Z0-9_.~%-]+", url.path) is not None
        and not url.fragment
    )


class OAuth:
    def __init__(self, base: str, state_file: Path):
        self.base = base
        self.state_file = state_file
        self.clients = {}
        self.pending = {}
        self.codes = {}
        self.paired = {}
        self.refresh = {}
        self.access = {}
        if state_file.exists():
            data = json.loads(state_file.read_text())
            if data["issuer"] != base:
                raise RuntimeError("The saved OAuth authorization belongs to a different HTTPS hostname.")
            self.clients = {
                client_id: OAuthClientInformationFull.model_validate(client)
                for client_id, client in data["clients"].items()
            }
            self.refresh = {
                key: RefreshToken.model_validate(token)
                for key, token in data["refresh"].items()
            }
            now = time.time()
            self.access = {
                token["token"]: (AccessToken.model_validate(token), refresh_key)
                for token, refresh_key in data["access"]
                if token["expires_at"] > now and refresh_key in self.refresh
            }

    def persist(self):
        paired_clients = {token.client_id for token in self.refresh.values()}
        data = {
            "issuer": self.base,
            "clients": {key: self.clients[key].model_dump(mode="json") for key in paired_clients},
            "refresh": {key: token.model_dump(mode="json") for key, token in self.refresh.items()},
            "access": [(token.model_dump(mode="json"), key) for token, key in self.access.values()],
        }
        with NamedTemporaryFile(mode="w", dir=self.state_file.parent, delete=False) as file:
            staging = Path(file.name)
            try:
                json.dump(data, file)
                file.flush()
                os.fsync(file.fileno())
                staging.replace(self.state_file)
            finally:
                staging.unlink(missing_ok=True)

    async def get_client(self, client_id):
        return self.clients.get(client_id)

    async def register_client(self, client):
        if not client.redirect_uris or not all(allowed_callback(str(uri)) for uri in client.redirect_uris):
            # Report only hosts and paths to diagnose Google client compatibility.
            for uri in client.redirect_uris or []:
                parsed = urlsplit(str(uri))
                print(f"Unsupported OAuth callback: {parsed.hostname}{parsed.path}", flush=True)
            raise RegistrationError("invalid_redirect_uri", "Expected a Google OAuth callback.")
        if len(self.clients) >= 64:
            protected = {token.client_id for token in self.refresh.values()}
            protected.update(client_id for client_id, _ in self.pending.values())
            oldest = next((key for key in self.clients if key not in protected), None)
            if oldest is None:
                raise RegistrationError("invalid_client_metadata", "Too many active OAuth clients.")
            self.clients.pop(oldest)
        print(f"Registered OAuth client ({client.token_endpoint_auth_method})", flush=True)
        self.clients[client.client_id] = client

    async def authorize(self, client, params):
        if params.resource not in (None, self.base + "/mcp"):
            raise AuthorizeError("invalid_request", "Unknown MCP resource.")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", params.code_challenge):
            raise AuthorizeError("invalid_request", "PKCE S256 is required.")
        if len(self.pending) >= 32:
            # Keep recent attempts available without a timer or unbounded memory.
            oldest = next(iter(self.pending))
            self.pending.pop(oldest)
            self.codes.pop(self.paired.pop(oldest, ""), None)
        request_id = secrets.token_urlsafe(24)
        self.pending[request_id] = (client.client_id, params)
        return f"{self.base}/pair/{request_id}"

    async def load_authorization_code(self, client, authorization_code):
        return self.codes.get(authorization_code)

    def issue(self, refresh):
        now = int(time.time())
        self.access = {key: pair for key, pair in self.access.items() if pair[0].expires_at > now}
        token = AccessToken(
            token=secrets.token_urlsafe(32), client_id=refresh.client_id,
            scopes=refresh.scopes, expires_at=now + ACCESS_TTL, resource=self.base + "/mcp",
        )
        self.access[token.token] = (token, refresh.token)
        self.persist()
        return OAuthToken(
            access_token=token.token, refresh_token=refresh.token,
            expires_in=ACCESS_TTL, scope=SCOPE,
        )

    async def exchange_authorization_code(self, client, authorization_code):
        if self.codes.pop(authorization_code.code, None) is None:
            raise TokenError("invalid_grant")
        for request_id, paired_code in list(self.paired.items()):
            if paired_code == authorization_code.code:
                self.paired.pop(request_id)
                self.pending.pop(request_id, None)
                break
        refresh = RefreshToken(
            token=secrets.token_urlsafe(32), client_id=client.client_id, scopes=[SCOPE],
            expires_at=None, resource=self.base + "/mcp",
        )
        self.refresh[refresh.token] = refresh
        return self.issue(refresh)

    async def load_refresh_token(self, client, refresh_token):
        return self.refresh.get(refresh_token)

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        if refresh_token.token not in self.refresh:
            raise TokenError("invalid_grant")
        return self.issue(refresh_token)

    async def load_access_token(self, token):
        pair = self.access.get(token)
        return pair[0] if pair and pair[1] in self.refresh else None

    async def revoke_token(self, token):
        refresh_key = self.access.get(token.token, (None, token.token))[1]
        self.refresh.pop(refresh_key, None)
        self.access = {
            key: value for key, value in self.access.items() if value[1] != refresh_key
        }
        self.persist()


def app(base, port, pairing_code, state_dir):
    oauth = OAuth(base, state_dir / "oauth.json")
    server = FastMCP(
        "Codex Loop Mac",
        instructions=(
            "Use the local Codex Loop runtime for the user's Mac task. Start with loop_runtime_status, "
            "then use an existing task or start one with the exact request. Only locally approved "
            "workspaces and workflows are available. Verify the result before loop_finish."
        ),
        stateless_http=True, json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[urlsplit(base).netloc, f"127.0.0.1:{port}"],
            allowed_origins=[base],
        ),
        auth_server_provider=oauth,
        auth=AuthSettings(
            issuer_url=base, resource_server_url=base + "/mcp", validate_token_resource=True,
            required_scopes=[SCOPE],
            client_registration_options=ClientRegistrationOptions(
                enabled=True, valid_scopes=[SCOPE], default_scopes=[SCOPE],
                client_secret_expiry_seconds=31536000,
            ),
            revocation_options=RevocationOptions(enabled=True),
        ),
    )

    @server.custom_route("/.well-known/oauth-protected-resource", methods=["GET"])
    async def resource_metadata(request):
        return JSONResponse({
            "resource": base + "/mcp",
            "authorization_servers": [base],
            "scopes_supported": [SCOPE],
            "bearer_methods_supported": ["header"],
        })

    @server.custom_route("/pair/{request_id}", methods=["GET", "POST"])
    async def pair(request):
        request_id = request.path_params["request_id"]
        pending = oauth.pending.get(request_id)
        if not pending:
            return HTMLResponse("This request is no longer active. Return to Gemini.", status_code=410)
        client_id, params = pending
        callback_origin = f"https://{urlsplit(str(params.redirect_uri)).netloc}"
        headers = {
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                f"default-src 'none'; form-action 'self' {callback_origin}; frame-ancestors 'none'"
            ),
            "Referrer-Policy": "no-referrer",
        }
        if request.method == "GET":
            return HTMLResponse(
                "<!doctype html><meta charset=utf-8><title>Codex Loop Mac</title>"
                "<h1>Connect Gemini to Codex Loop Mac</h1>"
                "<p>Allow Gemini to run Codex Loop in a private sandbox or a project "
                "and workflow you explicitly approve on this Mac.</p>"
                "<p>Enter the pairing code shown by the local Codex Loop launcher.</p>"
                "<form method=post><label>Pairing code <input name=code type=password required "
                "maxlength=64 autocomplete=off></label> <button>Allow Gemini</button></form>",
                headers=headers,
            )
        async with request.form(max_fields=4, max_part_size=1024) as form:
            supplied = str(form.get("code", "")).strip()
        if not supplied.isascii() or not secrets.compare_digest(supplied, pairing_code):
            return HTMLResponse("Invalid pairing code. Go back and try again.", status_code=403, headers=headers)
        now = time.time()
        oauth.codes = {key: code for key, code in oauth.codes.items() if code.expires_at > now}
        code = oauth.paired.get(request_id)
        if code not in oauth.codes:
            code = secrets.token_urlsafe(32)
            oauth.codes[code] = AuthorizationCode(
                code=code, scopes=[SCOPE], expires_at=now + CODE_TTL, client_id=client_id,
                code_challenge=params.code_challenge, redirect_uri=params.redirect_uri,
                redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
                resource=params.resource,
            )
            oauth.paired[request_id] = code
        callback = construct_redirect_uri(str(params.redirect_uri), code=code, state=params.state)
        return HTMLResponse(
            "<!doctype html><meta charset=utf-8><title>Codex Loop Mac</title>"
            "<h1>Pairing code accepted</h1><p>Finish authorization with Google.</p>"
            f'<p><a href="{escape(callback, quote=True)}">Continue to Google</a></p>',
            headers=headers,
        )

    register_codex_loop(server, state_dir)
    web_app = server.streamable_http_app()

    async def log_oauth_steps(request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/pair/"):
            path = "/pair"
        if path in {"/", "/mcp", "/authorize", "/register", "/pair", "/token", "/revoke"} or path.startswith("/.well-known/"):
            print(f"{request.method} {path} → {response.status_code}", flush=True)
        return response

    web_app.add_middleware(BaseHTTPMiddleware, dispatch=log_oauth_steps)
    return web_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="Stable public HTTPS origin, without /mcp")
    parser.add_argument("--port", type=int, default=18765, help="Local loopback port")
    parser.add_argument("--state-dir", type=Path, required=True)
    args = parser.parse_args()
    origin = urlsplit(args.origin)
    if (origin.scheme != "https" or not origin.hostname or origin.username is not None
            or origin.path or origin.query or origin.fragment):
        parser.error("--origin must be a public HTTPS origin with no path or credentials")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be a valid TCP port")

    os.umask(0o077)
    state_dir = args.state_dir.expanduser().resolve()
    state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if state_dir.stat().st_uid != os.getuid() or state_dir.stat().st_mode & 0o077:
        parser.error("--state-dir must be private and owned by the current user")
    pairing_code = secrets.token_urlsafe(18)
    web_app = app(args.origin, args.port, pairing_code, state_dir)
    print(f"MCP URL: {args.origin}/mcp", flush=True)
    print(f"Pairing code (keep local): {pairing_code}", flush=True)
    uvicorn.run(web_app, host="127.0.0.1", port=args.port, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
