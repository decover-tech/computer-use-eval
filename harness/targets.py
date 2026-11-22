"""Where Decover runs for the eval (config/targets.yaml), and how the eval signs in there.

Remote targets (stage, prod) use the desktop device login: the eval asks for a device
code, a person approves it in the browser while signed in as the eval account (MFA stays
with the person), and the eval keeps the tokens in ``~/.cueval/auth/<target>.json``
(mode 600). The server rotates the refresh token on every use (``device_auth_routes.py``),
so refreshing happens under a file lock with an atomic write: two processes can never
spend the same refresh token. Tokens are never printed, logged or put in a record; the
account is shown from the access token's claims.
"""
from __future__ import annotations

import base64
import fcntl
import json
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

import yaml

from .contracts import TargetConfig, Targets
from .home import Home, ensure_dir, home

REPO = Path(__file__).resolve().parents[1]
CLIENT_ID = "decover-computer"
CLIENT_HEADER = f"{CLIENT_ID}/eval"
OAUTH = "/master/api/v1/plugins/oauth"
DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
REFRESH_MARGIN_S = 120
#: The four client features the web app sends (frontend/src/data/api/computer.ts:18-23).
WEB_FEATURES = ("render.blocks@1", "evidence.web@1", "render.question@1", "render.suggestions@1")


class AuthError(RuntimeError):
    """Sign-in is missing, expired or refused. The message never contains a token."""


def load_targets(path: Path = REPO / "config" / "targets.yaml") -> Targets:
    return Targets.model_validate(yaml.safe_load(path.read_text()))


def get_target(name: str, targets: Optional[Targets] = None) -> TargetConfig:
    cfg = getattr(targets or load_targets(), name)
    if not cfg.enabled:
        raise AuthError(f"target {name} is disabled in config/targets.yaml (prod waits for the owner's decision O-1)")
    return cfg


def _redact(text: str, secrets: tuple[str, ...]) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "[redacted]")
    return text


def http_json(method: str, url: str, body: Any = None, headers: Optional[dict] = None, timeout: float = 30,
              secrets: tuple[str, ...] = ()) -> tuple[int, Any]:
    """One JSON request to Decover. HTTP errors return (status, body) so OAuth errors can be read."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={**({"content-type": "application/json"} if data is not None else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()[:2000].decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, _redact(raw, secrets)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AuthError(_redact(f"{url}: {e}", secrets)) from None


def _oauth_error(body: Any) -> str:
    """The OAuth error code: ``{"error": ...}`` from device_auth_routes._oauth_error, else FastAPI's ``detail``."""
    if isinstance(body, dict):
        return str(body.get("error") or body.get("detail") or body)
    return str(body)


def claims(access_token: str) -> dict:
    """The access token's payload (unverified: for showing who is signed in, never for trust)."""
    try:
        payload = access_token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        return {}


class TokenStore:
    """``~/.cueval/auth/<target>.json`` (mode 600) behind ``~/.cueval/locks/auth-<target>.lock``."""

    def __init__(self, target: str, data_home: Optional[Home] = None):
        h = data_home or home()
        self._home = h
        self.path = h.auth / f"{target}.json"
        self.lock_path = h.locks / f"auth-{target}.lock"

    @contextmanager
    def locked(self) -> Iterator[None]:
        ensure_dir(self._home.locks)
        with open(self.lock_path, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def read(self) -> Optional[dict]:
        return json.loads(self.path.read_text()) if self.path.exists() else None

    def write(self, tokens: dict) -> None:
        ensure_dir(self.path.parent, private=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.touch(mode=0o600)
        tmp.chmod(0o600)
        tmp.write_text(json.dumps(tokens))
        tmp.replace(self.path)


def _adopt(raw: dict) -> dict:
    return {"access_token": raw["access_token"], "refresh_token": raw.get("refresh_token", ""),
            "expires_at": time.time() + float(raw.get("expires_in", 3600)), "client_id": CLIENT_ID}


class RemoteAuth:
    def __init__(self, name: str, cfg: TargetConfig, store: Optional[TokenStore] = None,
                 sleep: Callable[[float], None] = time.sleep):
        if cfg.auth != "device_login":
            raise AuthError(f"{name} does not use device login")
        self.name, self.cfg = name, cfg
        self.origin = cfg.origin.rstrip("/")
        self.store = store or TokenStore(name)
        self._sleep = sleep

    def login(self, notify: Callable[[str, str], None], timeout_s: float = 600) -> dict:
        """Device login: a person approves the code in the browser; returns the signed-in account's claims."""
        status, code = http_json("POST", f"{self.origin}{OAUTH}/device/code", {"client_id": CLIENT_ID, "scope": "plugin"})
        if status != 200:
            raise AuthError(f"device code refused ({status}): {_oauth_error(code)}")
        notify(code["user_code"], code.get("verification_uri_complete") or code["verification_uri"])
        interval = float(code.get("interval", 5))
        deadline = time.monotonic() + min(timeout_s, float(code.get("expires_in", timeout_s)))
        while time.monotonic() < deadline:
            self._sleep(interval)
            status, body = http_json("POST", f"{self.origin}{OAUTH}/device/token",
                                     {"grant_type": DEVICE_GRANT, "device_code": code["device_code"], "client_id": CLIENT_ID},
                                     secrets=(code["device_code"],))
            if status == 200:
                tokens = _adopt(body)
                with self.store.locked():
                    self.store.write(tokens)
                return claims(tokens["access_token"])
            err = _oauth_error(body)
            if err == "slow_down":
                interval += 5
            elif err != "authorization_pending":
                raise AuthError(f"sign-in failed: {err}")
        raise AuthError("sign-in was not approved in time; run the login again")

    def access_token(self) -> str:
        """A valid access token, refreshed (once, across processes) when it is about to expire."""
        with self.store.locked():
            tokens = self.store.read()
            if not tokens:
                raise AuthError(f"not signed in to {self.name}: run `cueval decover login --target {self.name}`")
            if tokens["expires_at"] - time.time() > REFRESH_MARGIN_S:
                return tokens["access_token"]
            status, body = http_json("POST", f"{self.origin}{OAUTH}/device/refresh",
                                     {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": CLIENT_ID},
                                     secrets=(tokens["refresh_token"], tokens["access_token"]))
            if status != 200:
                raise AuthError(f"the {self.name} sign-in expired ({_oauth_error(body)}): run "
                                f"`cueval decover login --target {self.name}` again")
            fresh = _adopt(body)
            self.store.write(fresh)  # the old refresh token is spent: write the new one before anything else
            return fresh["access_token"]

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token()}", "X-Decover-Client": CLIENT_HEADER}

    def get(self, path: str, timeout: float = 30) -> Any:
        token = self.access_token()
        status, body = http_json("GET", f"{self.origin}{path}", headers={"Authorization": f"Bearer {token}",
                                                                          "X-Decover-Client": CLIENT_HEADER},
                                 timeout=timeout, secrets=(token,))
        if status != 200:
            raise AuthError(f"GET {path}: HTTP {status}: {_redact(str(body), (token,))[:300]}")
        return body


def check(name: str, auth: RemoteAuth) -> dict:
    """Read-only facts about a signed-in remote target: who, which org, skills and Computer capabilities."""
    who = claims(auth.access_token())
    skills = auth.get("/master/api/v1/skills")
    boot = auth.get("/master/api/v1/plugins/computer/bootstrap?protocol=1&features=" + ",".join(WEB_FEATURES))
    return {"target": name, "origin": auth.origin, "account": who.get("email"), "org_id": who.get("org_id"),
            "token_audience": who.get("aud"), "skills_version": skills.get("version"), "skills_offered": len(skills.get("skills", [])),
            "computer_protocol": boot.get("protocol"), "computer_capabilities": boot.get("capabilities"),
            "computer_effort": boot.get("effort"), "computer_web": boot.get("web"), "computer_skills": boot.get("skills")}
