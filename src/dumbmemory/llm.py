"""LLM access with honest accounting: usage tokens captured from every response.

Anthropic Messages API via urllib (stdlib only). A Mock provider exists so the
whole harness runs offline in tests and dry-runs.
"""
from __future__ import annotations
import json, time, urllib.request, urllib.error
from dataclasses import dataclass, field

# claude-haiku-4-5 list prices, USD per million tokens (recorded Dec 2026)
PRICE_IN, PRICE_OUT = 1.0 / 1e6, 5.0 / 1e6
MODEL = "claude-haiku-4-5"

@dataclass
class LLMResult:
    text: str
    in_tokens: int
    out_tokens: int
    latency_s: float
    model: str
    @property
    def cost_usd(self) -> float:
        return self.in_tokens * PRICE_IN + self.out_tokens * PRICE_OUT

@dataclass
class Ledger:
    entries: list = field(default_factory=list)
    def add(self, r: LLMResult, arm: str, qid: str, stage: str):
        self.entries.append({"arm": arm, "qid": qid, "stage": stage, **r.__dict__})
    def totals(self) -> dict:
        return {
            "calls": len(self.entries),
            "in_tokens": sum(e["in_tokens"] for e in self.entries),
            "out_tokens": sum(e["out_tokens"] for e in self.entries),
            "cost_usd": round(sum(e["cost_usd"] for e in self.entries), 4),
        }

def _post(url: str, headers: dict, body: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())

class Anthropic:
    def __init__(self, api_key: str, model: str = MODEL):
        self.api_key, self.model = api_key, model
    def chat(self, system: str, user: str, max_tokens: int = 300) -> LLMResult:
        t0 = time.time()
        body = {"model": self.model, "max_tokens": max_tokens, "system": system,
                "messages": [{"role": "user", "content": user}]}
        last = None
        for attempt in range(5):
            try:
                out = _post("https://api.anthropic.com/v1/messages",
                            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                             "content-type": "application/json"}, body)
                break
            except urllib.error.HTTPError as e:
                last = e
                if e.code in (429, 500, 503, 529):
                    time.sleep(2 ** attempt * 1.5)
                    continue
                raise
            except urllib.error.URLError as e:
                last = e; time.sleep(2 ** attempt * 1.5)
        else:
            raise RuntimeError(f"LLM call failed after retries: {last}")
        u = out.get("usage", {})
        return LLMResult(
            text="".join(b.get("text", "") for b in out.get("content", [])),
            in_tokens=u.get("input_tokens", 0), out_tokens=u.get("output_tokens", 0),
            latency_s=round(time.time() - t0, 3), model=out.get("model", self.model))

class Mock:
    """Deterministic offline provider: goldish answer if key terms of the gold
    answer appear in the context, else NOT_ENOUGH_INFORMATION."""
    def chat(self, system: str, user: str, max_tokens: int = 300) -> LLMResult:
        t0 = time.time()
        marker = "GOLD:"
        gold = ""
        if marker in user:
            gold = user.split(marker)[1].split("\n")[0].strip()
        key_terms = [w for w in gold.lower().split() if len(w) > 3][:3]
        ctx = user.lower()
        hit = all(t in ctx for t in key_terms) if key_terms else False
        text = gold if hit else "NOT ENOUGH INFORMATION"
        return LLMResult(text, in_tokens=len(user) // 4, out_tokens=len(text) // 4,
                         latency_s=round(time.time() - t0, 4), model="mock")
