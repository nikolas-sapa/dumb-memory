"""Runner: prepare / validate-judge / run / report. CLI entry point."""
from __future__ import annotations
import argparse, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.dumbmemory import split as sp, markdownize as md, arms as am, judge as jd, stats as st
from src.dumbmemory.llm import Anthropic, Mock, Ledger

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data", "longmemeval_s.json")
STORES = os.path.join(ROOT, "stores")
VECCACHE = os.path.join(ROOT, "stores", "_veccache")
RESULTS = os.path.join(ROOT, "results")
SEALED = os.path.join(ROOT, "sealed")

ANSWER_SYSTEM = ("You answer questions about a user's conversation history using ONLY the "
                 "provided context. Quote no more than one sentence. If the context does not "
                 "contain the answer, reply exactly: NOT ENOUGH INFORMATION.")

def _provider(name: str):
    if name == "mock":
        return Mock()
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY not set; use --provider mock")
    return Anthropic(key)

def cmd_prepare(args):
    qs = md.load_questions(DATA)
    splits = sp.split_qids([q["question_id"] for q in qs])
    qmap = md.by_id(qs)
    for name in ("dev", "final"):
        os.makedirs(os.path.join(STORES, name), exist_ok=True)
        subset = [qmap[i] for i in splits[name]]
        md.build_stores(subset, os.path.join(STORES, name))
        print(f"{name}: {len(subset)} stores built")
    json.dump(splits, open(os.path.join(ROOT, "splits.json"), "w"), indent=1)
    print("splits.json written (final qids NOT yet locked; run `seal` to lock)")

def cmd_seal(args):
    splits = json.load(open(os.path.join(ROOT, "splits.json")))
    os.makedirs(SEALED, exist_ok=True)
    path = os.path.join(SEALED, "final_lock.json")
    sp.write_lock(path, splits["final"])
    print(f"sealed {path} sha256={sp.lock_digest(path)}")

def cmd_validate_judge(args):
    llm = _provider(args.provider)
    qs = md.load_questions(DATA)
    splits = json.load(open(os.path.join(ROOT, "splits.json")))
    qmap = md.by_id(qs)
    dev = [qmap[i] for i in splits["dev"]]
    rep = jd.validate_judge(llm, dev, os.path.join(RESULTS, "judge_validation.json"), n=args.n)
    print(json.dumps(rep, indent=1))

def _run_one(llm, q, arm, mock, ingest_ledger):
    store = os.path.join(STORES, q["_split"], q["question_id"])
    if arm == "fullctx":
        ctx, rstats = am.arm_fullctx(store, q["question"])
    elif arm == "vec":
        ctx, rstats = am.arm_vec(store, q["question"], VECCACHE, ingest_ledger)
    else:
        ctx, rstats = am.ARMS[arm](store, q["question"])
    user = f"Context:\n{ctx}\n\nQuestion: {q['question']}"
    if mock:
        user += f"\nGOLD: {q['answer']}"
    ans = llm.chat(ANSWER_SYSTEM, user, max_tokens=300)
    verdict, jres = jd.judge_answer(llm, q["question"], q["answer"], ans.text)
    return {"qid": q["question_id"], "qtype": q["question_type"], "arm": arm,
            "answer": ans.text, "verdict": verdict,
            "gold": q["answer"] if mock else "",
            "in_tokens": ans.in_tokens, "out_tokens": ans.out_tokens,
            "answer_cost": ans.cost_usd, "answer_latency_s": ans.latency_s,
            "judge_in": jres.in_tokens, "judge_out": jres.out_tokens,
            "judge_cost": jres.cost_usd, **rstats}

def cmd_run(args):
    llm = _provider(args.provider)
    qs = md.load_questions(DATA)
    qmap = md.by_id(qs)
    if args.split == "final":
        lock = json.load(open(os.path.join(SEALED, "final_lock.json")))
        qids = lock["question_ids"]
        digest = sp.lock_digest(os.path.join(SEALED, "final_lock.json"))
        print(f"final split: {len(qids)} qids, lock sha256={digest}")
        order = sorted(qids, key=sp._h)
        if args.arm == "fullctx":
            qids = order[:sp.FULLCTX_SUBSAMPLE_N]
        elif args.arm == "vec":
            qids = order[:sp.VEC_SUBSAMPLE_N]
    else:
        qids = json.load(open(os.path.join(ROOT, "splits.json")))["dev"]
        if args.arm == "vec":
            qids = sorted(qids, key=sp._h)[:sp.VEC_SUBSAMPLE_N // 2]
    qids = qids[:args.limit] if args.limit else qids
    todo = []
    for qid in qids:
        q = dict(qmap[qid]); q["_split"] = args.split
        todo.append(q)
    ingest_ledger, out_rows = [], []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, llm, q, args.arm, args.provider == "mock", ingest_ledger): q
                for q in todo}
        for fut in as_completed(futs):
            try:
                out_rows.append(fut.result())
            except Exception as e:
                print(f"  ! {futs[fut]['question_id']}: {type(e).__name__} {e}", file=sys.stderr)
    out_rows.sort(key=lambda r: r["qid"])
    os.makedirs(RESULTS, exist_ok=True)
    out_path = os.path.join(RESULTS, f"{args.split}_{args.arm}.jsonl")
    with open(out_path, "w") as f:
        for r in out_rows:
            f.write(json.dumps(r) + "\n")
    if ingest_ledger:
        json.dump(ingest_ledger, open(os.path.join(RESULTS, f"{args.split}_{args.arm}_ingest.json"), "w"))
    acc = sum(1 for r in out_rows if r["verdict"] == "C") / max(1, len(out_rows))
    cost = sum(r["answer_cost"] + r["judge_cost"] for r in out_rows)
    print(f"{args.split}/{args.arm}: n={len(out_rows)} acc={acc:.3f} cost=${cost:.2f} "
          f"wall={time.time()-t0:.0f}s -> {out_path}")

def cmd_report(args):
    rows = {}
    for arm in ("lastk", "grep", "fts5", "vec", "fullctx"):
        p = os.path.join(RESULTS, f"final_{arm}.jsonl")
        if os.path.exists(p):
            rows[arm] = [json.loads(l) for l in open(p)]
    if not rows:
        raise SystemExit("no final results yet")
    base = {r["qid"]: r["verdict"] == "C" for r in rows["grep"]}
    lines = ["# Results — sealed final split\n",
             "| arm | n | acc | tok/q (in+out) | $/q | p50 s | p95 s |", "|---|---|---|---|---|---|---|"]
    for arm, rs in rows.items():
        n = len(rs)
        acc = sum(1 for r in rs if r["verdict"] == "C") / n
        tok = sum(r["in_tokens"] + r["out_tokens"] for r in rs) / n
        cost = sum(r["answer_cost"] + r["judge_cost"] for r in rs) / n
        lat = sorted(r["answer_latency_s"] for r in rs)
        p50 = lat[n // 2]; p95 = lat[int(n * 0.95) - 1]
        lines.append(f"| {arm} | {n} | {acc:.3f} | {tok:.0f} | ${cost:.4f} | {p50:.1f} | {p95:.1f} |")
    lines.append("\n## Paired analyses vs grep (primary)\n")
    for arm in rows:
        if arm == "grep": continue
        b = {r["qid"]: r["verdict"] == "C" for r in rows[arm]}
        common = sorted(set(base) & set(b))
        pairs = {q: (b[q], base[q]) for q in common}
        res = st.analyze(pairs)
        lines.append(f"- **{arm} vs grep**: acc {res['accuracy_arm']:.3f} vs {res['accuracy_baseline']:.3f}, "
                     f"delta {res['observed_delta']:+.3f} CI95 {res['ci95']}, sign test p={res['p_value']:.4f} (n={res['n']})")
    open(os.path.join(RESULTS, "SUMMARY.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

def main():
    ap = argparse.ArgumentParser(prog="dumb-memory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare").set_defaults(fn=cmd_prepare)
    sub.add_parser("seal").set_defaults(fn=cmd_seal)
    p = sub.add_parser("validate-judge"); p.add_argument("--provider", default="real"); p.add_argument("--n", type=int, default=100); p.set_defaults(fn=cmd_validate_judge)
    p = sub.add_parser("run"); p.add_argument("arm"); p.add_argument("--split", choices=["dev", "final"], default="dev")
    p.add_argument("--provider", default="real"); p.add_argument("--limit", type=int, default=0)
    p.add_argument("--workers", type=int, default=8); p.set_defaults(fn=cmd_run)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    args = ap.parse_args()
    args.fn(args)

if __name__ == "__main__":
    main()
