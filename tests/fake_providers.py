"""A local HTTP stand-in for the model providers' APIs, for meter tests (no network, no spend).

Each API answers at ``<base>/<api>`` (Google at ``<base>/google.generate/<model>``) in the
provider's own response shape, with a usage block. ``mode`` per API selects ok, http401_echo
(echoes the request's auth headers in the error body), slow, no_usage or drop.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APIS = ("anthropic.messages", "openai.chat", "openai.responses", "openrouter.chat", "google.generate", "perplexity.agent")


def answer(api: str, usage: dict | None, openrouter_cost: float | None) -> dict:
    if api == "anthropic.messages":
        return {"content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn",
                **({"usage": usage or {"input_tokens": 1000, "output_tokens": 500}} if usage is not False else {})}
    if api in ("openai.chat", "openrouter.chat"):
        u = usage or {"prompt_tokens": 1000, "completion_tokens": 500, "prompt_tokens_details": {"cached_tokens": 200},
                      "completion_tokens_details": {"reasoning_tokens": 100}}
        if api == "openrouter.chat" and openrouter_cost is not None and usage is not False:
            u = {**u, "cost": openrouter_cost}
        return {"choices": [{"message": {"content": '{"ok": true}'}}], **({"usage": u} if usage is not False else {})}
    if api == "openai.responses":
        return {"output": [{"type": "web_search_call"}, {"type": "message", "content": [{"type": "output_text", "text": "ok"}]}],
                **({"usage": usage or {"input_tokens": 1000, "output_tokens": 500}} if usage is not False else {})}
    if api == "google.generate":
        return {"candidates": [{"content": {"parts": [{"text": "{}"}]}}],
                **({"usageMetadata": usage or {"promptTokenCount": 1000, "candidatesTokenCount": 400, "thoughtsTokenCount": 100}}
                   if usage is not False else {})}
    if api == "perplexity.agent":
        return {"output": [], **({"usage": usage or {"input_tokens": 10, "output_tokens": 20, "cost": {"total_cost": 0.5}}}
                                 if usage is not False else {})}
    raise ValueError(api)


class FakeProviders:
    def __init__(self):
        self.mode: dict[str, str] = {}
        self.usage: dict[str, object] = {}
        self.openrouter_cost: float | None = 0.07
        self.slow_s = 2.0
        self.requests: list[dict] = []
        self._lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # keep test output clean
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
                parts = self.path.strip("/").split("/")
                api = parts[0]
                with outer._lock:
                    outer.requests.append({"api": api, "path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()},
                                           "body": body})
                mode = outer.mode.get(api, "ok")
                if api != "google.generate" and not body.get("model"):
                    self._send(400, json.dumps({"error": {"message": "No models provided", "code": 400}}))
                    return
                if mode == "drop":
                    self.close_connection = True
                    self.wfile.flush()
                    self.connection.shutdown(2)
                    return
                if mode == "http401_echo":
                    echo = json.dumps({"error": "bad key", "saw": {k: v for k, v in self.headers.items()
                                                                     if k.lower() in ("authorization", "x-api-key", "x-goog-api-key")}})
                    self._send(401, echo)
                    return
                if mode == "slow":
                    time.sleep(outer.slow_s)
                usage = False if mode == "no_usage" else outer.usage.get(api)
                self._send(200, json.dumps(answer(api, usage, outer.openrouter_cost)))

            def _send(self, code: int, text: str):
                data = text.encode()
                self.send_response(code)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def endpoints(self) -> dict[str, str]:
        return {api: f"{self.base}/{api}" + ("/{model}" if api == "google.generate" else "") for api in APIS}

    def close(self) -> None:
        self.server.shutdown()
