"""Targets and sign-in: device login with a person approving, rotating refresh under a lock, no token leaks."""
import json
import stat
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from harness import targets as tg
from harness.contracts import TargetConfig

SENTINEL_ACCESS = "SENTINEL-ACCESS"


def _jwt(n: int) -> str:
    import base64
    claims = {"email": "eval@example.org", "org_id": "org-eval", "aud": "decover-computer", "n": n}
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJIUzI1NiJ9.{body}.{SENTINEL_ACCESS}-{n}"


class FakeOAuth:
    """The device-login routes as device_auth_routes.py answers them (OAuth errors are HTTP 400 {"error": ...})."""

    def __init__(self, pending=2, expires_in=3600):
        self.pending, self.expires_in, self.refreshes, self.spent = pending, expires_in, 0, set()
        self.issued = 0
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                auth = self.headers.get("authorization", "")
                if not auth.startswith("Bearer eyJ"):
                    return self._send(401, {"detail": "Not authenticated"})
                if self.path.startswith("/master/api/v1/skills"):
                    return self._send(200, {"version": "abc123", "maxSelected": 5, "categories": [], "skills": [{"name": "s"}]})
                if self.path.startswith("/master/api/v1/plugins/computer/bootstrap"):
                    return self._send(200, {"protocol": {"negotiated": 1}, "capabilities": {"web": True}, "effort": {}, "web": {},
                                            "skills": {"catalogue": "2026.11.22"}, "fileops": {}})
                self._send(404, {"detail": "no"})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)))
                if self.path.endswith("/device/code"):
                    return self._send(200, {"device_code": "DEV-CODE", "user_code": "ABCD-EFGH", "interval": 0, "expires_in": 600,
                                            "verification_uri": "https://example.org/device",
                                            "verification_uri_complete": "https://example.org/device#user_code=ABCD-EFGH"})
                if self.path.endswith("/device/token"):
                    if outer.pending > 0:
                        outer.pending -= 1
                        return self._send(400, {"error": "authorization_pending"})
                    return self._send(200, outer._tokens())
                if self.path.endswith("/device/refresh"):
                    if body["refresh_token"] in outer.spent:
                        return self._send(400, {"error": "invalid_grant"})  # a rotated token is single-use
                    outer.spent.add(body["refresh_token"])
                    outer.refreshes += 1
                    return self._send(200, outer._tokens())
                self._send(404, {"detail": "no"})

            def _send(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.origin = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def _tokens(self):
        self.issued += 1
        return {"access_token": _jwt(self.issued), "token_type": "Bearer", "expires_in": self.expires_in,
                "refresh_token": f"SENTINEL-REFRESH-{self.issued}", "scope": "plugin"}


@pytest.fixture
def oauth():
    f = FakeOAuth()
    yield f
    f.server.shutdown()


def _auth(oauth, name="stage"):
    # The fake listens on plain http on 127.0.0.1; a real remote origin must be https (TargetConfig enforces it).
    cfg = TargetConfig.model_construct(origin=oauth.origin, auth="device_login", org=None, matters={}, enabled=True)
    return tg.RemoteAuth(name, cfg, sleep=lambda s: None)


def test_the_checked_in_targets_are_valid_and_prod_is_off():
    t = tg.load_targets()
    assert t.local.origin == "http://localhost:9080" and t.stage.origin == "https://staging.decover.ai"
    with pytest.raises(tg.AuthError, match="O-1"):
        tg.get_target("prod", t)


def test_device_login_waits_for_the_person_and_stores_tokens_privately(oauth):
    shown = []
    who = _auth(oauth).login(lambda code, url: shown.append((code, url)))
    assert shown == [("ABCD-EFGH", "https://example.org/device#user_code=ABCD-EFGH")]
    assert who["email"] == "eval@example.org" and who["org_id"] == "org-eval"
    store = tg.TokenStore("stage")
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600 and stat.S_IMODE(store.path.parent.stat().st_mode) == 0o700


def test_a_refused_or_unapproved_login_fails_cleanly(oauth):
    oauth.pending = 10**6
    with pytest.raises(tg.AuthError, match="not approved in time"):
        _auth(oauth).login(lambda *a: None, timeout_s=0.05)


def test_an_expiring_token_is_refreshed_once_even_with_parallel_callers(oauth):
    auth = _auth(oauth)
    oauth.expires_in = 60  # inside the refresh margin: every reader wants a refresh
    auth.login(lambda *a: None)
    oauth.expires_in = 3600
    got = []
    threads = [threading.Thread(target=lambda: got.append(auth.access_token())) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert oauth.refreshes == 1 and len(set(got)) == 1  # one rotation; nobody spent a rotated token


def test_a_spent_refresh_token_asks_for_a_new_login(oauth):
    auth = _auth(oauth)
    oauth.expires_in = 60
    auth.login(lambda *a: None)
    oauth.spent.add(auth.store.read()["refresh_token"])
    with pytest.raises(tg.AuthError, match="cueval decover login --target stage"):
        auth.access_token()


def test_check_is_read_only_and_never_shows_a_token(oauth, capsys):
    auth = _auth(oauth)
    auth.login(lambda *a: None)
    facts = tg.check("stage", auth)
    assert facts["account"] == "eval@example.org" and facts["skills_version"] == "abc123"
    assert facts["computer_skills"] == {"catalogue": "2026.11.22"}
    text = json.dumps(facts) + capsys.readouterr().out
    assert SENTINEL_ACCESS not in text and "SENTINEL-REFRESH" not in text


def test_errors_never_carry_a_token(oauth):
    auth = _auth(oauth)
    auth.login(lambda *a: None)
    with pytest.raises(tg.AuthError) as e:
        auth.get("/master/api/v1/nowhere")
    assert SENTINEL_ACCESS not in str(e.value)


def test_not_signed_in_is_a_clear_error(tmp_path):
    cfg = TargetConfig(origin="https://staging.decover.ai", auth="device_login")
    with pytest.raises(tg.AuthError, match="not signed in to stage"):
        tg.RemoteAuth("stage", cfg).access_token()


def test_cli_refuses_prod_and_has_nothing_to_sign_in_locally(capsys):
    from harness import cli
    assert cli.main(["targets", "check", "--target", "prod"]) == 1
    assert cli.main(["decover", "login", "--target", "local"]) == 0
    out = capsys.readouterr().out
    assert "O-1" in out and "nothing to sign in" in out
