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
            except (urllib.error.URLError, OSError) as e:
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

# Gemini 2.5 Flash list prices, USD per million tokens (verified Dec 2026)
GEMINI_PRICE_IN, GEMINI_PRICE_OUT = 0.30 / 1e6, 2.50 / 1e6
GEMINI_MODEL = "gemini-2.5-flash"

class Gemini:
    def __init__(self, api_key: str, model: str = GEMINI_MODEL):
        self.api_key, self.model = api_key, model
    def chat(self, system: str, user: str, max_tokens: int = 300) -> LLMResult:
        t0 = time.time()
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.0},
        }
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent?key={self.api_key}")
        last = None
        for attempt in range(7):
            try:
                out = _post(url, {"content-type": "application/json"}, body)
                break
            except urllib.error.HTTPError as e:
                last = e
                if e.code in (429, 500, 503):
                    time.sleep(min(60, 4 * 2 ** attempt)); continue
                raise
            except (urllib.error.URLError, OSError) as e:
                last = e; time.sleep(2 ** attempt * 1.5)
        else:
            raise RuntimeError(f"Gemini call failed after retries: {last}")
        u = out.get("usageMetadata", {})
        text = "".join(p.get("text", "") for p in
                       out.get("candidates", [{}])[0].get("content", {}).get("parts", []))
        return LLMResult(text=text,
                         in_tokens=u.get("promptTokenCount", 0),
                         out_tokens=u.get("candidatesTokenCount", 0),
                         latency_s=round(time.time() - t0, 3), model=self.model)
    @property
    def price(self):
        return GEMINI_PRICE_IN, GEMINI_PRICE_OUT

# Local Qwen via Ollama — free; usage counts from the server
QWEN_MODEL = "qwen3:0.6b"

class OllamaChat:
    price = (0.0, 0.0)
    def __init__(self, model: str = QWEN_MODEL):
        self.model = model
    def chat(self, system: str, user: str, max_tokens: int = 300) -> LLMResult:
        t0 = time.time()
        body = {"model": self.model, "stream": False, "think": False,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "options": {"num_predict": max_tokens, "num_ctx": 16384, "temperature": 0.0}}
        req = urllib.request.Request("http://localhost:11434/api/chat",
            data=json.dumps(body).encode(), headers={"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            out = json.loads(r.read())
        u = out.get("usage", {}) or {}
        return LLMResult(text=out.get("message", {}).get("content", ""),
                         in_tokens=u.get("prompt_tokens", out.get("prompt_eval_count", 0)),
                         out_tokens=u.get("completion_tokens", out.get("eval_count", 0)),
                         latency_s=round(time.time() - t0, 3), model=self.model)
    def cost_usd(self):  # parity with LLMResult property shape
        return 0.0

# cost at Gemini prices for a result
def gemini_cost(r: LLMResult) -> float:
    return r.in_tokens * GEMINI_PRICE_IN + r.out_tokens * GEMINI_PRICE_OUT
