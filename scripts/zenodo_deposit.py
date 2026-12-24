#!/usr/bin/env python3
"""Create a Zenodo deposit with a citable DOI. Requires ZENODO_TOKEN
(zenodo.org -> Settings -> Applications -> Personal access tokens -> deposit:write)."""
import json, os, urllib.request

TOKEN = os.environ["ZENODO_TOKEN"]
BASE = "https://zenodo.org/api/deposit/depositions"

def req(url, method="GET", data=None, params=""):
    r = urllib.request.Request(url + params, method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "content-type": "application/json"},
        data=json.dumps(data).encode() if data else None)
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read())

dep = req(BASE, "POST", {
    "metadata": {
        "title": "BM25 beats the embeddings, and everything beats the haystack: "
                 "a pre-registered, sealed, token-matched shootout for agent-memory retrieval",
        "upload_type": "publication", "publication_type": "preprint",
        "description": "Sealed-split, token-matched comparison of retrieval mechanisms "
                       "(keyword, BM25, embeddings) for long-horizon agent memory on "
                       "LongMemEval-S, with a two-sided-validated LLM judge and a "
                       "contamination probe. BM25 wins; the full-haystack paste loses; "
                       "benchmark leakage is 15%.",
        "creators": [{"name": "Sapalidis, Nikolas"}],
        "keywords": ["agent memory", "retrieval", "BM25", "embeddings", "LongMemEval", "LLM evaluation"],
        "access_right": "open", "license": "mit",
        "related_identifiers": [{"identifier": "https://github.com/nikolas-sapa/dumb-memory",
                                  "relation": "isSupplementTo", "scheme": "url"}],
    }})["id"]
print("deposit id:", dep)
bucket = req(f"{BASE}/{dep}")["links"]["bucket"]
for f in ("paper/paper.pdf", "PRE-REGISTRATION.md", "results/DEVIATIONS.md",
          "results/COSTS.md", "results/SUMMARY.md",
          "results/judge_validation2_claude.json"):
    if os.path.exists(f):
        r = urllib.request.Request(f"{bucket}/{os.path.basename(f)}", method="PUT",
            headers={"Authorization": f"Bearer {TOKEN}"},
            data=open(f, "rb").read())
        urllib.request.urlopen(r, timeout=120)
        print("uploaded", f)
pub = req(f"{BASE}/{dep}/actions/publish", "POST")
print("DOI:", pub["doi"])
