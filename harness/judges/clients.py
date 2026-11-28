"""Judge clients over each vendor's REST API (stdlib only). Keys come from environment variables."""
from __future__ import annotations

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
    usage: list[dict] = field(default_factory=list)  # one entry per call, where the provider reports it

    def key(self) -> str:
        k = os.environ.get(self.api_key_env, "")
        if not k:
            raise JudgeError(f"{self.api_key_env} is not set (judge {self.id})")
        return k

    def version(self) -> str:
        return f"{self.provider}:{self.model}"

    def complete(self, system: str, user: str) -> str:
        if self.model.startswith("SET_"):
            raise JudgeError(f"judge {self.id}: set a real model id in the judges config (got {self.model!r})")
        if self.provider == "anthropic":
            body = {"model": self.model, "max_tokens": self.params.get("max_tokens", 8000), "system": system,
                    "messages": [{"role": "user", "content": user}]}
            if "temperature" in self.params:
                body["temperature"] = self.params["temperature"]
            r = _post("https://api.anthropic.com/v1/messages", {"x-api-key": self.key(), "anthropic-version": "2023-06-01"}, body)
            return "".join(b.get("text", "") for b in r.get("content", []))
        if self.provider in ("openai", "openrouter"):
            body = {"model": self.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "response_format": {"type": "json_object"}}
            if "temperature" in self.params:
                body["temperature"] = self.params["temperature"]
            if self.provider == "openrouter":
                body["usage"] = {"include": True}  # ask for the billed cost of this call
                if "provider" in self.params:
                    body["provider"] = self.params["provider"]  # pin the upstream host so reruns hit the same deployment
            host = "openrouter.ai/api" if self.provider == "openrouter" else "api.openai.com"
            r = _post(f"https://{host}/v1/chat/completions", {"authorization": f"Bearer {self.key()}"}, body)
            if "choices" not in r:  # OpenRouter reports upstream failures in a 200 body
                raise JudgeError(f"{self.id}: {json.dumps(r.get('error', r))[:300]}")
            self.usage.append(r.get("usage") or {})
            return r["choices"][0]["message"]["content"]
        if self.provider == "google":
            body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": {"responseMimeType": "application/json", **({"temperature": self.params["temperature"]} if "temperature" in self.params else {})}}
            r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.key()}", {}, body)
            return "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        if self.provider == "mock":
            return mock_response(user, self.params.get("mode", "good"))
        raise JudgeError(f"unknown provider {self.provider}")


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
