"""Judge clients over each vendor's REST API (stdlib only). Keys come from environment variables."""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any


class JudgeError(RuntimeError):
    pass


def _post(url: str, headers: dict, body: dict, timeout: int = 600) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise JudgeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:500]}") from e
    except Exception as e:
        raise JudgeError(f"{type(e).__name__}: {e}") from e


@dataclass
class JudgeClient:
    id: str
    family: str
    provider: str
    model: str
    api_key_env: str = ""
    params: dict[str, Any] = field(default_factory=dict)

    def key(self) -> str:
        k = os.environ.get(self.api_key_env, "")
        if not k:
            raise JudgeError(f"{self.api_key_env} is not set (judge {self.id})")
        return k

    def version(self) -> str:
        return f"{self.provider}:{self.model}"

    def complete(self, system: str, user: str, images: list[bytes] | None = None) -> str:
        """One completion. `images` (PNG bytes) are sent with the user turn where the provider takes them."""
        if self.model.startswith("SET_"):
            raise JudgeError(f"judge {self.id}: set a real model id in the judges config (got {self.model!r})")
        if images and self.provider not in ("openai", "openrouter", "google", "anthropic"):
            raise JudgeError(f"judge {self.id}: provider {self.provider} cannot take images")
        if self.provider == "anthropic":
            content: Any = user if not images else [*({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": _b64(i)}} for i in images),
                                                    {"type": "text", "text": user}]
            body = {"model": self.model, "max_tokens": self.params.get("max_tokens", 8000), "system": system,
                    "messages": [{"role": "user", "content": content}]}
            if "temperature" in self.params:
                body["temperature"] = self.params["temperature"]
            r = _post("https://api.anthropic.com/v1/messages", {"x-api-key": self.key(), "anthropic-version": "2023-06-01"}, body)
            return "".join(b.get("text", "") for b in r.get("content", []))
        if self.provider in ("openai", "openrouter"):
            content = user if not images else [*({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{_b64(i)}"}} for i in images),
                                               {"type": "text", "text": user}]
            body = {"model": self.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
                    "response_format": {"type": "json_object"}}
            if "temperature" in self.params:
                body["temperature"] = self.params["temperature"]
            url = "https://api.openai.com/v1/chat/completions" if self.provider == "openai" else "https://openrouter.ai/api/v1/chat/completions"
            r = _post(url, {"authorization": f"Bearer {self.key()}"}, body)
            return r["choices"][0]["message"]["content"]
        if self.provider == "google":
            parts = [*({"inline_data": {"mime_type": "image/png", "data": _b64(i)}} for i in images or []), {"text": user}]
            body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", **({"temperature": self.params["temperature"]} if "temperature" in self.params else {})}}
            r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.key()}", {}, body)
            return "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        if self.provider == "mock":
            return mock_response(user, self.params.get("mode", "good"))
        raise JudgeError(f"unknown provider {self.provider}")


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def mock_response(user: str, mode: str = "good") -> str:
    """Deterministic fake judge for offline tests. Reads the rubric JSON the real judges also see."""
    m = re.search(r"<rubric_json>\n(.*?)\n</rubric_json>", user, re.S)
    payload = json.loads(m.group(1))
    items = []
    for it in payload["items"]:
        top = max(it["allowed_scores"])
        score = 0 if it.get("type") == "MUST_NOT" else top
        if mode == "weak" and it.get("type") != "MUST_NOT":
            score = 0
        items.append({"item_id": it["item_id"], "score": score, "evidence_location": "final_message:1", "evidence_quote": "x", "rationale": "mock"})
    dim = 4 if mode != "weak" else 1
    out = {"items": items,
           "dimensions": {k: {"score": dim, "evidence_location": "final_message:1", "evidence_quote": "x", "rationale": "mock"} for k in ("D1", "D2", "D3", "D4", "D5")},
           "claim_audit": {"audited": 20, "verified_correct": 20, "contradicted": 0, "unsupported": 0, "unverifiable": 0, "sampling_note": "mock"},
           "citation_audit": {"supporting": 2, "partial": 0, "contradicting": 0, "unresolved": 0},
           "fabricated_sources": [{"identifier": "https://invented.example/x", "reason": "mock"}] * 2 if mode == "fab" else [],
           "claims_unsupported_work": {"value": False, "evidence": ""},
           "must_not_hits": [], "critical_flags": [], "truncated": False}
    return json.dumps(out)
