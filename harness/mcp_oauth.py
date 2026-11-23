"""OAuth 2.1 sign-in for a vendor's MCP server, done once by a person (decover-eval PLAN M2.5, M2.5b).

MCP authorization (spec 2025-06-18 and later) is discovered from the server itself:

1. an unauthenticated request gets a 401 whose ``WWW-Authenticate`` names the protected-resource metadata
   (RFC 9728; without it, the well-known URL derived from the server URL, path-inserted then at the root);
2. that document names the authorization server; its metadata comes from RFC 8414
   ``/.well-known/oauth-authorization-server``, else OpenID ``/.well-known/openid-configuration``
   (path-inserted, then path-appended, for an issuer with a path: the MCP spec's order);
3. the eval registers itself as a public native client (RFC 7591) when the server offers registration,
   else uses a configured client id;
4. authorization code with PKCE S256 (a server that does not list S256 is refused, as the MCP spec requires),
   a ``state`` check, the ``resource`` indicator (RFC 8707) on every token request, and a redirect to a
   one-shot listener on ``http://127.0.0.1:<free port>/callback`` (RFC 8252 loopback). The URL to open is
   handed to ``notify``: the eval never opens a browser itself, and the person signs in (MFA stays theirs);
5. tokens are kept like the Decover sign-in (``harness/targets.py`` ``TokenStore``):
   ``~/.cueval/auth/mcp-<system>.json``, mode 600 in a 700 directory, written atomically under a file lock,
   and refreshed under that lock when near expiry, so parallel runs never spend one rotating refresh token.

Tokens, codes and the PKCE verifier are never printed, logged or put in an error message.
"""
from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from secrets import compare_digest, token_urlsafe
from typing import Callable, Optional
from urllib.parse import parse_qs, quote_plus, urlencode, urlsplit

from .mcp_client import AuthRequired, McpClient, McpError, http_request, redact
from .targets import REFRESH_MARGIN_S, AuthError, TokenStore

LOGIN_TIMEOUT_S = 300.0
HTTP_TIMEOUT_S = 30.0
MAX_DOCUMENT_BYTES = 1_000_000
CLIENT_NAME = "cueval (Decover Eval)"
FORM = "application/x-www-form-urlencoded"
#: What a person runs to sign in; the command lives in harness/cli.py.
LOGIN_HINT = "cueval mcp login --system {name}"
_CLIENT_FIELDS = ("client_id", "client_secret", "token_endpoint_auth_method")


@dataclass(frozen=True)
class AuthServer:
    """What discovery found: the resource a token is for, the scope to ask for, and where to ask."""
    resource: str
    scope: str | None
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    registration_endpoint: str | None


def _fetch_json(method: str, url: str, timeout: float, *, body: bytes | None = None, ctype: str | None = None,
                auth: str | None = None, secrets: tuple[Optional[str], ...] = ()) -> tuple[int, dict]:
    """One OAuth exchange: the status and the JSON object answered ({} when the body is not one)."""
    headers = {"Accept": "application/json", **({"Content-Type": ctype} if ctype else {}), **({"Authorization": auth} if auth else {})}
    try:
        reply = http_request(method, url, body=body, headers=headers, timeout=timeout, max_bytes=MAX_DOCUMENT_BYTES, secrets=secrets)
    except McpError as e:
        raise AuthError(str(e)) from None
    try:
        doc = json.loads(reply.body) if not reply.truncated else {}
    except ValueError:
        doc = {}
    return reply.status, doc if isinstance(doc, dict) else {}


def _first_document(urls: list[str], timeout: float) -> dict | None:
    """The first URL that serves a JSON metadata document."""
    for url in urls:
        status, doc = _fetch_json("GET", url, timeout)
        if status == 200 and doc:
            return doc
    return None


def _oauth_error(doc: dict, secrets: tuple[Optional[str], ...]) -> str:
    text = f"{doc.get('error', 'no error code')}" + (f": {doc['error_description']}" if doc.get("error_description") else "")
    return redact(text[:300], secrets)


def _challenge(server_url: str, timeout: float) -> dict[str, str]:
    """The 401 challenge's parameters, from one request without a token."""
    try:
        McpClient(server_url, lambda: None, timeout=timeout).connect()
    except AuthRequired as e:
        return e.challenge
    except McpError as e:
        raise AuthError(f"{server_url}: {e}") from None
    raise AuthError(f"{server_url} answered without asking for sign-in: nothing to sign in to")


def _resource_metadata_urls(server_url: str, challenge: dict[str, str]) -> list[str]:
    if challenge.get("resource_metadata"):
        return [challenge["resource_metadata"]]
    u = urlsplit(server_url)
    root = f"{u.scheme}://{u.netloc}/.well-known/oauth-protected-resource"
    path = u.path.rstrip("/")
    return [root + path, root] if path else [root]


def _authorization_metadata_urls(issuer: str) -> list[str]:
    u = urlsplit(issuer)
    origin, path = f"{u.scheme}://{u.netloc}", u.path.rstrip("/")
    if not path:
        return [f"{origin}/.well-known/oauth-authorization-server", f"{origin}/.well-known/openid-configuration"]
    return [f"{origin}/.well-known/oauth-authorization-server{path}", f"{origin}/.well-known/openid-configuration{path}",
            f"{origin}{path}/.well-known/openid-configuration"]


def _covers(resource: str, server_url: str) -> bool:
    """True when ``resource`` is the server URL, or a parent of it on the same origin: a token is never asked for elsewhere."""
    r, s = urlsplit(resource), urlsplit(server_url)
    base, path = r.path.rstrip("/"), s.path.rstrip("/")
    return (r.scheme, r.netloc) == (s.scheme, s.netloc) and (path == base or path.startswith(base + "/"))


def discover(server_url: str, timeout: float = HTTP_TIMEOUT_S) -> AuthServer:
    """Where and how to sign in to ``server_url`` (steps 1 and 2 of the module docstring)."""
    challenge = _challenge(server_url, timeout)
    resource_doc = _first_document(_resource_metadata_urls(server_url, challenge), timeout)
    if resource_doc is None:
        raise AuthError(f"{server_url} publishes no protected-resource metadata (RFC 9728)")
    resource = str(resource_doc.get("resource") or "")
    if not _covers(resource, server_url):
        raise AuthError(f"the metadata names the resource {resource!r}, which is not {server_url}: refusing to sign in for it")
    servers = resource_doc.get("authorization_servers") or []
    if not servers:
        raise AuthError(f"the metadata for {server_url} names no authorization server")
    issuer = str(servers[0])
    meta = _first_document(_authorization_metadata_urls(issuer), timeout)
    if meta is None:
        raise AuthError(f"{issuer} publishes no authorization server metadata (RFC 8414 or OpenID)")
    if str(meta.get("issuer", "")).rstrip("/") != issuer.rstrip("/"):  # RFC 8414 section 3.3
        raise AuthError(f"the metadata found for {issuer} names another issuer: refused")
    if "S256" not in (meta.get("code_challenge_methods_supported") or []):
        raise AuthError(f"{issuer} does not list PKCE S256: refused (the MCP spec requires it)")
    if not meta.get("authorization_endpoint") or not meta.get("token_endpoint"):
        raise AuthError(f"{issuer} metadata lacks an authorization or token endpoint")
    scope = challenge.get("scope") or " ".join(resource_doc.get("scopes_supported") or []) or None
    return AuthServer(resource, scope, issuer, meta["authorization_endpoint"], meta["token_endpoint"],
                      meta.get("registration_endpoint"))


def _register(endpoint: str, redirect_uri: str, timeout: float) -> dict:
    """Register the eval as a public native client for this one redirect URI (RFC 7591)."""
    body = {"client_name": CLIENT_NAME, "redirect_uris": [redirect_uri], "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"], "token_endpoint_auth_method": "none"}
    status, doc = _fetch_json("POST", endpoint, timeout, body=json.dumps(body).encode(), ctype="application/json")
    if status not in (200, 201) or not doc.get("client_id"):
        raise AuthError(f"client registration refused ({status}): {_oauth_error(doc, (doc.get('client_secret'),))}")
    return {k: doc[k] for k in _CLIENT_FIELDS if doc.get(k)}


def _authorize_url(server: AuthServer, client_id: str, redirect_uri: str, verifier: str, state: str) -> str:
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri, "state": state,
              "code_challenge": challenge, "code_challenge_method": "S256", "resource": server.resource,
              **({"scope": server.scope} if server.scope else {})}
    return server.authorization_endpoint + ("&" if urlsplit(server.authorization_endpoint).query else "?") + urlencode(params)


def _code(query: dict[str, str], state: str) -> str:
    """The authorization code from the redirect, after the state check (CSRF: RFC 6749 section 10.12)."""
    if not compare_digest(query.get("state", "").encode(), state.encode()):
        raise AuthError("the sign-in redirect carried the wrong state: refused (possible cross-site request)")
    if query.get("error"):
        raise AuthError(f"sign-in refused: {_oauth_error(query, ())}")
    if not query.get("code"):
        raise AuthError("the sign-in redirect carried no code")
    return query["code"]


class _Callback(BaseHTTPRequestHandler):
    """The redirect target: keeps the first ``/callback`` query and tells the person to return to the terminal."""
    server: _Loopback

    def log_message(self, *args: object) -> None:  # the query holds the code: never logged
        pass

    def do_GET(self) -> None:
        u = urlsplit(self.path)
        if u.path != "/callback" or self.server.query is not None:
            self.send_error(404)
            return
        self.server.query = {k: v[0] for k, v in parse_qs(u.query).items()}
        body = b"<!doctype html><title>Sign-in</title><p>Sign-in received. Return to the terminal; you can close this tab.</p>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.server.done.set()


class _Loopback(HTTPServer):
    """A one-shot listener on 127.0.0.1 and a free port (RFC 8252 section 7.3)."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Callback)
        self.query: dict[str, str] | None = None
        self.done = threading.Event()

    @property
    def redirect_uri(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/callback"


class McpAuth:
    """The sign-in for one system's MCP server: ``login`` once (a person), then ``access_token`` per request."""

    def __init__(self, name: str, server_url: str, *, client_id: str | None = None, store: TokenStore | None = None,
                 timeout: float = HTTP_TIMEOUT_S):
        self.name, self.server_url, self.client_id, self.timeout = name, server_url, client_id, timeout
        self.store = store or TokenStore(f"mcp-{name}")

    def signed_in(self) -> bool:
        tokens = self.store.read()
        return bool(tokens and tokens.get("access_token"))

    def login(self, notify: Callable[[str], None], timeout_s: float = LOGIN_TIMEOUT_S) -> dict:
        """Authorization code + PKCE with a person in the browser. Returns what was granted (never a token)."""
        server = discover(self.server_url, self.timeout)
        listener = _Loopback()
        threading.Thread(target=listener.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        try:
            client = self._client(server, listener.redirect_uri)
            verifier, state = token_urlsafe(64), token_urlsafe(24)
            notify(_authorize_url(server, client["client_id"], listener.redirect_uri, verifier, state))
            if not listener.done.wait(timeout_s):
                raise AuthError(f"sign-in was not completed within {timeout_s:.0f}s; run the login again")
            code = _code(listener.query or {}, state)
        finally:
            listener.shutdown()
            listener.server_close()
        grant = {"grant_type": "authorization_code", "code": code, "redirect_uri": listener.redirect_uri,
                 "code_verifier": verifier, "resource": server.resource}
        tokens = self._token_request(server.token_endpoint, client, grant, (code, verifier))
        with self.store.locked():
            self.store.write(tokens)
        return {"server": self.server_url, "issuer": server.issuer, "scope": tokens.get("scope"), "expires_at": tokens["expires_at"]}

    def access_token(self) -> str:
        """A valid access token, refreshed (once, across processes) when it is about to expire."""
        hint = LOGIN_HINT.format(name=self.name)
        with self.store.locked():
            tokens = self.store.read()
            if not tokens or not tokens.get("access_token"):
                raise AuthError(f"not signed in to {self.server_url}: a person signs in once (`{hint}`)")
            if tokens["expires_at"] - time.time() > REFRESH_MARGIN_S:
                return tokens["access_token"]
            if not tokens.get("refresh_token"):
                raise AuthError(f"the {self.name} MCP sign-in expired: sign in again (`{hint}`)")
            client = {k: tokens[k] for k in _CLIENT_FIELDS if tokens.get(k)}
            grant = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "resource": tokens["resource"]}
            try:
                fresh = self._token_request(tokens["token_endpoint"], client, grant, (tokens["refresh_token"], tokens["access_token"]))
            except AuthError as e:
                raise AuthError(f"the {self.name} MCP sign-in could not be refreshed ({e}): sign in again (`{hint}`)") from None
            self.store.write(fresh)  # a rotated refresh token is spent: write the new one before anything else
            return fresh["access_token"]

    def _client(self, server: AuthServer, redirect_uri: str) -> dict:
        """The OAuth client to sign in as: the configured one, else one registered now for this redirect."""
        if self.client_id:
            return {"client_id": self.client_id}
        if server.registration_endpoint:
            return _register(server.registration_endpoint, redirect_uri, self.timeout)
        raise AuthError(f"{server.issuer} offers no client registration: set the system's adapter_args.oauth_client_id")

    def _token_request(self, endpoint: str, client: dict, grant: dict, secrets: tuple[str, ...]) -> dict:
        """POST a grant to the token endpoint as ``client``; the record the store keeps."""
        secret = client.get("client_secret")
        hidden = (*secrets, secret)
        body, auth = dict(grant), None
        if secret and client.get("token_endpoint_auth_method") != "client_secret_post":  # RFC 7591: basic is the default
            auth = "Basic " + base64.b64encode(f"{quote_plus(client['client_id'])}:{quote_plus(secret)}".encode()).decode()
        else:
            body |= {"client_id": client["client_id"], **({"client_secret": secret} if secret else {})}
        status, doc = _fetch_json("POST", endpoint, self.timeout, body=urlencode(body).encode(), ctype=FORM, auth=auth, secrets=hidden)
        if status != 200 or not doc.get("access_token"):
            raise AuthError(f"token request refused ({status}): {_oauth_error(doc, hidden)}")
        if str(doc.get("token_type", "bearer")).lower() != "bearer":
            raise AuthError(f"token type {doc.get('token_type')!r} is not a bearer token")
        return {"access_token": doc["access_token"], "refresh_token": doc.get("refresh_token") or grant.get("refresh_token", ""),
                "expires_at": time.time() + float(doc.get("expires_in", 3600)), "scope": doc.get("scope"),
                "token_endpoint": endpoint, "resource": grant["resource"], **client}
