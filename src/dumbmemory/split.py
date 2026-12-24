"""Deterministic, salted dev/final split of LongMemEval-S question ids."""
from __future__ import annotations
import hashlib, json, os

SALT = "dumb-memory-v1"
DEV_N, FINAL_N = 100, 200
FULLCTX_SUBSAMPLE_N = 50
VEC_SUBSAMPLE_N = 100  # Amendment A (see PRE-REGISTRATION.md / results/DEVIATIONS.md)

def _h(qid: str) -> str:
    return hashlib.sha256((SALT + qid).encode()).hexdigest()

def split_qids(all_qids: list[str]) -> dict[str, list[str]]:
    order = sorted(all_qids, key=_h)
    return {
        "dev": order[:DEV_N],
        "final": order[DEV_N:DEV_N + FINAL_N],
        "unused": order[DEV_N + FINAL_N:],
    }

def fullctx_subsample(final_qids: list[str]) -> list[str]:
    return sorted(final_qids, key=_h)[:FULLCTX_SUBSAMPLE_N]

def write_lock(path: str, final_qids: list[str]) -> None:
    payload = {"salt": SALT, "n": len(final_qids), "question_ids": sorted(final_qids)}
    blob = json.dumps(payload, sort_keys=True, indent=1)
    digest = hashlib.sha256(blob.encode()).hexdigest()
    with open(path, "w") as f:
        f.write(blob + f'\n\n"sha256": "{digest}"\n')

def lock_digest(path: str) -> str:
    raw = open(path).read()
    import re
    m = re.search(r'"sha256": "([0-9a-f]{64})"', raw)
    return m.group(1) if m else ""
