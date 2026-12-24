#!/usr/bin/env python3
"""Generate publication diagrams from committed result artifacts."""
import glob, json, math, os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "paper", "figs")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linestyle": "--",
    "figure.dpi": 150,
})
C = {"lastk": "#9aa5b1", "grep": "#c47f17", "fts5": "#8a6db1", "vec": "#0f6b4f", "fullctx": "#a33131"}
ARM_LABEL = {"lastk": "last-4K\n(control)", "grep": "grep\n(markdown)", "fts5": "FTS5\n(BM25)",
             "vec": "vector\n(embeddings)", "fullctx": "full haystack\n(reference)"}

def load(arm, provider=""):
    suffix = f"_{provider}" if provider else ""
    p = os.path.join(RES, f"final_{arm}{suffix}.jsonl")
    if not os.path.exists(p):
        return None
    return [json.loads(l) for l in open(p)]

def wilson(k, n, z=1.96):
    if n == 0: return (0, 1)
    p = k / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n)) / d
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return center - half, center + half

def fig_frontier(arms):
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for arm, (n, acc, tok, lat_p95) in arms.items():
        k = round(acc * n)
        lo, hi = wilson(k, n)
        x = max(tok, 1000)
        ax.errorbar(x, acc*100, yerr=[[ (acc-lo)*100 ], [ (hi-acc)*100 ]],
                    fmt="o", ms=9, color=C[arm], capsize=4, lw=1.4, zorder=3)
        ax.annotate(ARM_LABEL[arm].replace("\n", " "), (x, acc*100),
                    textcoords="offset points", xytext=(8, 6), fontsize=8, color=C[arm])
    ax.set_xscale("log")
    ax.set_xlabel("prompt tokens per question (log scale)")
    ax.set_ylabel("accuracy on sealed final split (%)")
    ax.set_title("Accuracy vs. token cost — every point is an arm, error bars are Wilson 95% CI")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "frontier.png"))
    plt.close(fig)

def fig_forest(comparisons):
    """comparisons: list of (label, delta, lo, hi, p_raw, n)"""
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    ys = list(range(len(comparisons)))[::-1]
    for y, (label, delta, lo, hi, p_raw, n) in zip(ys, comparisons):
        color = C["vec"] if delta > 0 else C["fullctx"]
        ax.plot([lo*100, hi*100], [y, y], color=color, lw=2.2, solid_capstyle="round")
        ax.plot(delta*100, y, "o", color=color, ms=8)
        star = "*" if p_raw < 0.05 else ""
        ax.annotate(f"{delta*100:+.1f} pts{star}  (p={p_raw:.3f}, n={n})",
                    (hi*100, y), textcoords="offset points", xytext=(8, -3), fontsize=8)
    ax.axvline(0, color="#333", lw=0.8, ls=":")
    ax.set_yticks(ys); ax.set_yticklabels([c[0] for c in comparisons])
    ax.set_xlabel("accuracy delta vs grep (percentage points; bootstrap 95% CI)")
    ax.set_title("Paired differences vs. the grep arm — sealed final split")
    ax.set_xlim(min(-25, min(c[2] for c in comparisons)*100 - 4),
                max(30, max(c[3] for c in comparisons)*100 + 26))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "forest.png"))
    plt.close(fig)

def fig_pertype(pertype):
    """pertype: {qtype: {arm: acc}}"""
    types = sorted(pertype)
    arms = [a for a in ("lastk", "grep", "fts5", "vec", "fullctx")
            if any(a in pertype[t] for t in types)]
    x = np.arange(len(types))
    w = 0.8 / len(arms)
    fig, ax = plt.subplots(figsize=(7.6, 4.0))
    for i, arm in enumerate(arms):
        vals = [pertype[t].get(arm, np.nan)*100 for t in types]
        ax.bar(x + i*w - 0.4 + w/2, vals, w, label=arm, color=C[arm])
    labels = [t.replace("single-session-", "single-").replace("-session", "")
             for t in types]
    ax.set_xticks(x); ax.set_xticklabels([l.replace("multi", "multi-\nsession").replace("temporal-reasoning", "temporal") for l in labels], fontsize=8)
    ax.set_ylabel("accuracy (%)")
    ax.set_title("Accuracy by question type — the full-haystack collapse is a multi-session phenomenon")
    ax.legend(ncol=5, fontsize=8, loc="upper right", frameon=False)
    plt.setp(ax.get_xticklabels(), rotation=0)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "pertype.png"))
    plt.close(fig)

def fig_judge(judge_stats):
    """judge_stats: dict with leniency/strictness numbers."""
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    bars = [
        ("v1 plants\n(invalid, disclosed)", judge_stats.get("v1_leniency", 0.47), "#a33131"),
        ("v2 typed\nwrong plants", judge_stats.get("v2_leniency", 0.0), "#0f6b4f"),
        ("v3 model-made\nnear-misses", judge_stats.get("v3_leniency", 0.0), "#0f6b4f"),
        ("planted-correct\n(gold + paraphrase)", judge_stats.get("strictness", 1.0), "#0f4c81"),
    ]
    names = [b[0] for b in bars]
    vals = [b[1]*100 for b in bars]
    colors = [b[2] for b in bars]
    ax.bar(range(len(bars)), vals, color=colors, width=0.55)
    for i, v in enumerate(vals):
        ax.text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9, fontweight="bold")
    ax.axhline(20, color="#a33131", ls="--", lw=1)
    ax.text(len(bars)-0.4, 22, "leniency gate", color="#a33131", fontsize=8, ha="right")
    ax.set_xticks(range(len(bars))); ax.set_xticklabels(names, fontsize=8)
    ax.set_ylabel("acceptance rate (%)")
    ax.set_title("The judge, audited from both sides (dev split)")
    ax.set_ylim(0, 108)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "judge.png"))
    plt.close(fig)

def main():
    provider = sys.argv[1] if len(sys.argv) > 1 else ""
    # frontier
    arms = {}
    for arm in ("lastk", "grep", "fts5", "vec", "fullctx"):
        rs = load(arm, provider)
        if not rs: continue
        n = len(rs)
        acc = sum(1 for r in rs if r["verdict"] == "C") / n
        tok = sum(r["in_tokens"] for r in rs) / n
        lat = sorted(r["answer_latency_s"] for r in rs)
        arms[arm] = (n, acc, tok, lat[int(0.95*n)])
    if arms:
        fig_frontier(arms)
        print("frontier.png:", {k: round(v[1]*100, 1) for k, v in arms.items()})
    # forest: all pairs vs grep on common qids
    sys.path.insert(0, ROOT)
    from src.dumbmemory import stats as st
    g = load("grep", provider)
    if g:
        base = {r["qid"]: r["verdict"] == "C" for r in g}
        comps = []
        for arm in ("vec", "lastk", "fts5", "fullctx"):
            rs = load(arm, provider)
            if not rs: continue
            b = {r["qid"]: r["verdict"] == "C" for r in rs}
            common = sorted(set(base) & set(b))
            if len(common) < 20: continue
            res = st.analyze({q: (b[q], base[q]) for q in common})
            comps.append((f"{arm} vs grep", res["observed_delta"],
                          res["ci95"][0], res["ci95"][1], res["p_value"], res["n"]))
        if comps:
            fig_forest(comps)
            print("forest.png:", [(c[0], round(c[1], 3), c[4]) for c in comps])
    # per-type (grep arm rows carry qtype for every arm)
    pertype = {}
    for arm in ("lastk", "grep", "fts5", "vec", "fullctx"):
        rs = load(arm, provider)
        if not rs: continue
        for r in rs:
            pertype.setdefault(r["qtype"], {}).setdefault(arm, []).append(r["verdict"] == "C")
    if pertype:
        pt = {t: {a: sum(v)/len(v) for a, v in arms_d.items()} for t, arms_d in pertype.items()}
        fig_pertype(pt)
        print("pertype.png done")
    # judge
    jv1 = {"v1_leniency": 0.47}
    p2 = os.path.join(RES, "judge_validation2_claude.json")
    if os.path.exists(p2):
        rep = json.load(open(p2))["report"]
        jv1.update({"v2_leniency": rep["leniency_v2_typed_plants"],
                    "v3_leniency": rep["leniency_v3_near_miss"],
                    "strictness": rep["strictness_gold_verbatim_and_paraphrase"]})
    fig_judge(jv1)
    print("judge.png:", jv1)

if __name__ == "__main__":
    main()
