"""Retrieval arms. Every arm returns (context_text, retrieval_stats).

Retrieval budget B is enforced in tokens (chars/4), identical for lastk, grep,
fts5, vec. fullctx is the deliberately-unmatched reference arm.
"""
from __future__ import annotations
import json, os, re, sqlite3, time
from concurrent.futures import ThreadPoolExecutor

BUDGET_TOKENS = 4000
TURN_RE = re.compile(r"^- (user|assistant): ", re.M)

def _tokens(s: str) -> int:
    return max(1, len(s) // 4)

def _load_turns(store_dir: str) -> list[dict]:
    """Flatten a question store into chronological turns with session indexes."""
    turns = []
    files = sorted(f for f in os.listdir(store_dir) if f.endswith(".md"))
    for fname in files:
        sid = int(fname.split("_")[1].split(".")[0])
        text = open(os.path.join(store_dir, fname)).read()
        date = ""
        m = re.match(r"session date: (.+)", text)
        if m:
            date = m.group(1).strip()
        # TURN_RE.split yields [pre, role, content, role, content, ...]
        parts = TURN_RE.split(text)
        for i in range(1, len(parts) - 1, 2):
            role, content = parts[i], parts[i + 1].strip()
            turns.append({"session": sid, "role": role, "content": content, "date": date})
    return turns

def _pack(turns: list[str], budget: int = BUDGET_TOKENS) -> str:
    """Pack IN THE ORDER GIVEN (callers pass rank order, best first). If even the
    first item exceeds the budget, include it truncated — never return empty."""
    out, used = [], 0
    for t in turns:
        tk = _tokens(t)
        if used + tk > budget:
            if not out and t:
                out.append(t[:budget * 4]); used = budget
            break
        out.append(t); used += tk
    return "\n".join(out)

def _expand_neighbors(idxs: list[int], n: int, radius: int = 1) -> list[int]:
    """Shared packing policy for lexical arms: every hit turn brings its
    neighbors so evidence keeps its local dialogue context. PRESERVES RANK
    ORDER: iterate hits best-first, appending unseen neighbors."""
    keep, seen = [], set()
    for i in idxs:
        for j in range(max(0, i - radius), min(n, i + radius + 1)):
            if j not in seen:
                seen.add(j); keep.append(j)
    return keep

# ---------------- arms ----------------

def arm_lastk(store_dir: str, question: str) -> tuple[str, dict]:
    turns = _load_turns(store_dir)
    texts = [f"[s{t['session']} {t['date']}] {t['role']}: {t['content']}" for t in turns]
    acc, used = [], 0
    for t in reversed(texts):
        tk = _tokens(t)
        if used + tk > BUDGET_TOKENS: break
        acc.insert(0, t); used += tk
    return "\n".join(acc), {"retrieved_tokens": used, "items": len(acc)}

def _query_terms(question: str) -> list[str]:
    stop = {"what","who","when","where","which","the","a","an","of","to","in","and",
            "did","does","do","is","was","were","for","on","with","how","that","this",
            "did","user","assistant","me","my","i","their","they","it","at","as","be",
            "about","from","have","has","you","we","us","our","was","were","been"}
    return sorted({w for w in re.findall(r"[a-z0-9]+", question.lower())
                   if w not in stop and len(w) > 2})

def arm_grep(store_dir: str, question: str) -> tuple[str, dict]:
    t0 = time.time()
    turns = _load_turns(store_dir)
    terms = _query_terms(question)
    def score(t):
        c = t["content"].lower()
        return sum(len(re.findall(rf"\b{re.escape(term)}\b", c)) for term in terms)
    scored = [(score(t), i, t) for i, t in enumerate(turns)]
    hits = [s for s in scored if s[0] > 0]
    hits.sort(key=lambda x: (-x[0], x[1]))          # best first, stable
    ranked = [i for _, i, _ in hits[:BUDGET_TOKENS // 50]]
    keep = _expand_neighbors(ranked, len(turns))
    ranked_texts = [f"[s{turns[i]['session']} {turns[i]['date']}] {turns[i]['role']}: {turns[i]['content']}"
                    for i in keep]
    ctx = _pack(ranked_texts)
    return ctx, {"retrieved_tokens": _tokens(ctx), "items": len(ranked_texts),
                 "latency_s": round(time.time() - t0, 4), "zero_hit": not hits}

def arm_fts5(store_dir: str, question: str) -> tuple[str, dict]:
    t0 = time.time()
    turns = _load_turns(store_dir)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE t USING fts5(content)")
    rows = [f"{t['role']}: {t['content']}" for t in turns]
    db.executemany("INSERT INTO t(rowid, content) VALUES (?, ?)", list(enumerate(rows)))
    q = " OR ".join(f'"{w}"' for w in _query_terms(question)) or '""'
    try:
        ids = [r[0] for r in db.execute("SELECT rowid FROM t WHERE t MATCH ? ORDER BY bm25(t)", (q,))]
    except sqlite3.OperationalError:
        ids = []
    ranked = ids[:BUDGET_TOKENS // 50]
    keep = _expand_neighbors(ranked, len(rows))
    ranked_texts = [f"[s{turns[j]['session']} {turns[j]['date']}] {rows[j]}" for j in keep]
    ctx = _pack(ranked_texts)
    db.close()
    return ctx, {"retrieved_tokens": _tokens(ctx), "items": len(ranked_texts),
                 "latency_s": round(time.time() - t0, 4)}

# ---- vector arm (ollama nomic-embed-text, local, free) ----

def _ollama_embed(texts: list[str]) -> list[list[float]]:
    import urllib.request
    out = []
    for i in range(0, len(texts), 64):
        batch = [t[:4000] for t in texts[i:i + 64]]
        req = urllib.request.Request("http://localhost:11434/api/embed",
            data=json.dumps({"model": "nomic-embed-text", "input": batch}).encode(),
            headers={"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            out.extend(json.loads(r.read())["embeddings"])
    return out

def _chunks(turns: list[dict], size: int = 400) -> list[dict]:
    """Pack consecutive turns into ~size-token chunks, never splitting a turn."""
    chunks, cur, cur_n, meta = [], [], 0, []
    for t in turns:
        tk = _tokens(t["content"])
        if cur_n + tk > size and cur:
            chunks.append("\n".join(cur)); meta.append(meta_of); cur, cur_n = [], 0
        if not cur:
            meta_of = {"session": t["session"], "date": t["date"]}
        cur.append(f"{t['role']}: {t['content']}"); cur_n += tk
    if cur:
        chunks.append("\n".join(cur)); meta.append(meta_of)
    return [{"text": c, **m} for c, m in zip(chunks, meta)]

def _vec_cache_paths(cache_dir: str, qid: str) -> tuple[str, str]:
    return (os.path.join(cache_dir, f"{qid}.chunks.json"),
            os.path.join(cache_dir, f"{qid}.vecs.json"))

def arm_vec(store_dir: str, question: str, cache_dir: str, ingest_ledger: list) -> tuple[str, dict]:
    import numpy as np
    t0 = time.time()
    os.makedirs(cache_dir, exist_ok=True)
    cp, vp = _vec_cache_paths(cache_dir, os.path.basename(store_dir.rstrip("/")))
    if os.path.exists(cp) and os.path.exists(vp):
        chunks = json.load(open(cp))
        mat = np.load(vp)
    else:
        turns = _load_turns(store_dir)
        chunks = _chunks(turns)
        vecs = []
        for i in range(0, len(chunks), 32):
            batch = [c["text"] for c in chunks[i:i + 32]]
            vecs.extend(_ollama_embed(batch))
            ingest_ledger.append({"qid": os.path.basename(store_dir.rstrip("/")),
                                  "tokens": sum(_tokens(b) for b in batch)})
        mat = np.array(vecs, dtype=np.float32)
        json.dump(chunks, open(cp, "w"))
        with open(vp, "wb") as f:
            np.save(f, mat)
    qv = np.array(_ollama_embed([question])[0], dtype=np.float32)
    sims = mat @ qv / ((np.linalg.norm(mat, axis=1) * np.linalg.norm(qv)) + 1e-9)
    top = np.argsort(-sims)[:BUDGET_TOKENS // 50]
    texts = [f"[s{chunks[i]['session']} {chunks[i]['date']}] {chunks[i]['text']}" for i in top.tolist()]
    ctx = _pack(texts)  # rank order, not chronological
    return ctx, {"retrieved_tokens": _tokens(ctx), "items": len(texts),
                 "latency_s": round(time.time() - t0, 4)}

def arm_blind(store_dir: str, question: str) -> tuple[str, dict]:
    """Contamination probe: NO context at all. Accuracy above ~0 here means the
    answer model carries parametric knowledge of the benchmark keys."""
    return "", {"retrieved_tokens": 0, "items": 0, "blind": True}

def arm_fullctx(store_dir: str, question: str, max_tokens: int = 190000) -> tuple[str, dict]:
    turns = _load_turns(store_dir)
    texts = [f"[s{t['session']} {t['date']}] {t['role']}: {t['content']}" for t in turns]
    ctx, used = [], 0
    for t in texts:
        tk = _tokens(t)
        if used + tk > max_tokens: break
        ctx.append(t); used += tk
    return "\n".join(ctx), {"retrieved_tokens": used, "items": len(ctx)}

ARMS = {"lastk": arm_lastk, "grep": arm_grep, "fts5": arm_fts5}
