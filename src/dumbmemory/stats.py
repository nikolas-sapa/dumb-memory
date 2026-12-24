"""Precommitted statistics: paired sign test + question-bootstrap CI."""
from __future__ import annotations
import math, random

def sign_test(paired: list[tuple[bool, bool]]) -> dict:
    """Two-sided paired sign test on (arm_correct, baseline_correct)."""
    diffs = [(1 if a else 0) - (1 if b else 0) for a, b in paired]
    pos, neg = sum(1 for d in diffs if d > 0), sum(1 for d in diffs if d < 0)
    n = pos + neg
    if n == 0:
        return {"pos": pos, "neg": neg, "n_nonzero": 0, "p_value": 1.0}
    k = min(pos, neg)
    # exact binomial two-sided
    p = sum(math.comb(n, i) for i in range(0, k + 1)) * 2 / (2 ** n)
    return {"pos": pos, "neg": neg, "n_nonzero": n, "p_value": min(1.0, p)}

def bootstrap_delta_ci(paired: list[tuple[bool, bool]], n_boot: int = 2000,
                       seed: int = 11, alpha: float = 0.05) -> dict:
    rng = random.Random(seed)
    deltas = []
    for _ in range(n_boot):
        sample = [paired[rng.randrange(len(paired))] for _ in range(len(paired))]
        deltas.append(sum(1 for a, b in sample if a) / len(sample)
                      - sum(1 for a, b in sample if b) / len(sample))
    deltas.sort()
    lo = deltas[int(alpha / 2 * n_boot)]
    hi = deltas[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    obs = (sum(1 for a, b in paired if a) - sum(1 for a, b in paired if b)) / len(paired)
    return {"observed_delta": round(obs, 4), "ci95": [round(lo, 4), round(hi, 4)],
            "n": len(paired), "n_boot": n_boot}

def analyze(pairs_by_qid: dict[str, tuple[bool, bool]]) -> dict:
    paired = list(pairs_by_qid.values())
    acc_a = sum(1 for a, _ in paired if a) / max(1, len(paired))
    acc_b = sum(1 for _, b in paired if b) / max(1, len(paired))
    return {"accuracy_arm": round(acc_a, 4), "accuracy_baseline": round(acc_b, 4),
            **sign_test(paired), **bootstrap_delta_ci(paired)}
