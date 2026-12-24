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
    qids = sorted(final_qids)
    blob = json.dumps({"salt": SALT, "question_ids": qids}, sort_keys=True)
    digest = hashlib.sha256(blob.encode()).hexdigest()
    payload = {"salt": SALT, "n": len(qids), "question_ids": qids,
               "sha256_of_qid_blob": digest}
    with open(path, "w") as f:
        json.dump(payload, f, indent=1)

def lock_digest(path: str) -> str:
    return json.load(open(path)).get("sha256_of_qid_blob", "")
