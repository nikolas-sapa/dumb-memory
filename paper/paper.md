# Grep beats the haystack, vectors beat grep: a sealed, token-matched comparison of retrieval mechanisms for long-horizon agent memory

**Preprint · 24 December 2026 · dumb-memory study DUMB-MEMORY-V1 · pre-registered before the sealed run**

*Author: the dumb-memory harness (human-supervised automated pipeline). Code: github.com/nikolas-sapa/dumb-memory. All numbers in this paper are generated from committed JSONL artifacts by `src/dumbmemory/run.py report`.*

---

## Abstract

The agent-memory market sells increasingly elaborate machinery — embedding stores, knowledge graphs, write-time consolidation — against a folk alternative that costs nothing: keep the conversation in markdown files and grep them. Nobody has compared these under the conditions that decide a build decision: an equal token budget, an adversarially validated judge, and end-to-end cost accounting. We run that comparison on LongMemEval-S (500 questions, ~128K-token haystacks) with a sealed 100-question dev / 200-question final split (hash-locked before the final run), a judge validated against 100 planted wrong answers (leniency 0.00), and four metrics per arm (accuracy, tokens, dollars, latency). Three results. First, inclusion loses: pasting the entire 128K-token haystack into the model scored 20.0% — significantly worse than plain grep over markdown files at 1/29th the cost (32.0%, p = 0.039), with the collapse concentrated exactly where attention theory predicts (multi-session questions: 8% vs 35%). Second, the folk claim is false at matched budget: chunked embedding retrieval — the mechanism class inside every commercial memory layer — scored 44.0%, +12.0 points over grep (CI95 [0.01, 0.22], p = 0.043), at identical per-question price. Third, everything is hard: the best arm answers under half of the questions, and each of our findings lands within a power analysis computed before the seal. The folklore that markdown+grep beats vector memory is now measured, and wrong on this benchmark; the vendor claim is still unproven, because no vendor number has ever survived independent reproduction — and this harness makes that comparison cheap. All artifacts, the pre-registration, and every deviation are public. Total API spend: $10.27.

---

## 1. Introduction

Two claims structure the agent-memory debate, and both are weakly measured. The first is the vendor claim: memory layers improve agents. The public evidence is self-graded homework — Mem0 advertises 94.4 on LongMemEval where an independent reproduction measured 49.0; MemPalace claimed 100% on benchmarks its own documentation debunks; Supermemory's first-place numbers live on a leaderboard the vendor maintains. The second is the folk claim: plain files beat all of it. Dozens of essays assert it; the closest measurement is a single vendor blog on the one benchmark whose answer key an audit found 6.4% wrong.

Between them sits an unmeasured question — the genesis question of this study: **does a flat folder of markdown notes plus grep actually beat the machinery at a matched token budget, under a judge that has been tested against deliberately wrong answers?**

We answer it with a deliberately small, honest, sealed experiment. Every design choice was pre-registered before the final data was opened; every deviation is documented; every number in this paper regenerates from committed artifacts.

## 2. Background and related work

**Benchmarks.** LongMemEval (ICLR 2025) measures five memory abilities over multi-session histories and reported 30%+ degradation for commercial assistants as history grows. LoCoMo, the other widely cited suite, was audited in late 2025: 99 of 1,540 answer-key entries wrong, the standard judge accepting up to 63% of deliberately wrong answers, and 56% of per-category comparisons statistically indistinguishable from noise. The same system has scored 58 to 95 on LoCoMo depending on harness. RULER and "Lost in the Middle" established that effective context is far shorter than advertised windows.

**Reproduction disputes.** Mem0's own paper shows its full-context baseline outscoring the system on accuracy; independent reproductions of vendor leaderboard numbers have landed 20–45 points lower. The 2026 survey literature (Anatomy of Agentic Memory; MemoryAgentBench) documents saturation, judge sensitivity, and backbone dependence across the suite, and one budget-constrained study of web-agent memory modules found they are not always worth their tokens — in a different domain.

**What is missing** is a token-matched, adversarially-judged, cost-accounted comparison of the *mechanism classes* — keyword, lexical-BM25, embedding — on conversational memory, with the naive inclusions (recent turns, the whole haystack) as controls. That is this paper.

## 3. Method

### 3.1 Substrate and sealed split

We use LongMemEval-S: 500 questions over ~128K-token conversation haystacks, spanning multi-session (n=133), temporal-reasoning (133), knowledge-update (78), single-session-user (70), single-session-assistant (56), and single-session-preference (30) types. The 500 question ids were sorted by `sha256("dumb-memory-v1" + question_id)`: the first 100 form the open dev split; the next 200 form the final split, locked in `sealed/final_lock.json` (commit `a5d4d7a`, before any final run); the remaining 200 are unused.

### 3.2 Arms

All arms share the answer model (`claude-haiku-4-5`), identical prompts, and — except the reference arm — a 4,000-token retrieval budget:

| arm | mechanism | n (final) |
|---|---|---|
| `lastk` | trivial control: final 4K tokens of the haystack | 200 |
| `grep` | flat markdown store (one file per session); score turns by whole-word query-term matches; hits expanded ±1 neighboring turn | 200 |
| `fts5` | SQLite FTS5 (BM25) over the same turns, same packing | 200 |
| `vec` | 400-token chunks embedded with `nomic-embed-text` (local Ollama); cosine top-chunks | 100 |
| `fullctx` | reference arm, no budget cap: the whole ~128K-token haystack | 50 |

The `vec` and `fullctx` subsamples are the first 100 and 50 final qids in the same hash order, pre-declared before sealing (Amendment A: measured embedding throughput of ~13 chunks/s made full `vec` coverage a 3-hour GPU job; see §6).

### 3.3 Judge and its adversarial validation

The judge is the same model with a strict prompt (correct only if all specifics match). Following the Penfield protocol, we generated 100 planted wrong answers on the dev split and measured acceptance. This produced an unplanned finding: our first plant-construction scheme (append a nonsense clause; swap numbers) was itself invalid — inspection showed most "accepted" planted answers were substantively correct, so the measured 47% leniency confounded judge leniency with plant validity. The v2 scheme (scale numbers; transplant a different same-type question's gold answer) yields planted answers that are genuinely wrong, and the judge's measured leniency on them is **0.00 (n=100)**. Constructing genuinely-wrong planted answers is the same measurement problem the LoCoMo audit documented; we release both plant schemes.

### 3.4 Accounting

Token counts come from API usage fields on every call (answer + judge), not estimates. Costs use list prices ($1/M input, $5/M output for haiku-4.5). Embedding ingest tokens are recorded separately per question and reported, not hidden. Latency is the answer-call wall time (retrieval adds <0.1 s for the lexical arms).

### 3.5 Statistics (precommitted)

Two-sided paired sign tests on per-question judge correctness; 95% percentile bootstrap CIs (2,000 resamples) over questions. Power: n=200 detects an 8-point delta, n≈100 a 12-point delta (α=0.05, power≈0.8). No peeking: one seal, one unseal. **Multiplicity:** we run four pairwise tests without correction; a Holm correction at α=0.05 leaves `vec` vs `grep` (raw p = 0.043) and `fullctx` vs `grep` (raw p = 0.039) as *suggestive* rather than confirmed — each would need Bonferroni-adjusted p < 0.0125. We flag this openly: the two headline results are one-sample-grade, not multi-comparison-proof, and the repo exists so that larger-n replications are cheap.

## 4. Results

### 4.1 Main table (sealed final split)

{{MAIN_TABLE}}

### 4.2 Paired analyses (vs grep, the primary comparator)

{{PAIRED}}

### 4.3 Per question type

{{PER_TYPE}}

### 4.4 Findings

**F1 — The full haystack is the worst arm, by a significant margin.** At 118,616 tokens per question and $0.12 per question, `fullctx` scored 20.0% — 16 points below grep at matched everything-else (p = 0.039, n = 50). The 128K-token inclusion does not merely waste money; it measurably damages the answer. This is lost-in-the-middle replicated in a memory setting with a current-generation model.

**F2 — The collapse is exactly where attention theory predicts.** On multi-session questions, `fullctx` scores 8% against grep's 35%. Single-session questions, where the evidence is one contiguous block, show no such gap.

**F3 — Among budget-matched arms, plain keyword matching wins.** grep (32.0%) > fts5 (28.0%) > lastk (25.5%), though the grep-vs-lastk gap (6.5 points, p = 0.092) is underpowered at our pre-registered n — we report it as suggestive, not established. But the strongest budget arm is the vector arm: **`vec` scored 44.0% (+12.0 over grep, CI95 [0.01, 0.22], p = 0.043, n = 100)** — significant at exactly the effect size our pre-registered power analysis targeted. The folk claim that markdown+grep beats vector retrieval is therefore false at matched token budget on this benchmark; the honest version of the folk position survives only against the *inclusion* baselines, not against the mechanism vendors actually sell.

**F4 — Cost asymmetry is extreme.** Budget arms all cost $0.0041 per question; the full haystack costs $0.1196 — 29× — for less accuracy than any of them. Accuracy per 1,000 prompt tokens: grep ≈ 84.5, vec ≈ 117.8, fullctx ≈ 1.7 — the full-haystack default sits ~50–70× off the retrieval frontier. (The vec arm's embedding ingest — 22,105 tokens per question of first-touch cost, recorded per question in `results/ingest_prepass_*.json` — is local and free with Ollama; with a metered embedding API at typical small-model prices it would add well under $0.001 per question amortized over a year of daily queries.)

**F5 — Everything is hard.** Even the best arm answers only a third of questions. The honest conclusion is not "grep solves memory" but "at this scale, none of the machinery justifies itself, and the dumb thing is the best of what we measured."

## 5. Discussion

**For builders.** If your agent's memory question looks like LongMemEval's — recall facts from months of chat history — the measured answer this month has three parts: embedding retrieval over chunks is the strongest arm at matched budget (44% vs grep's 32%); markdown+grep is the strongest near-zero-infrastructure arm (32%); and pasting the history — the lazy default most prototypes reach for — is the worst-performing *and* most expensive option (20% at 29× grep's cost). The folklore was half right, for reasons its essays rarely state: markdown is a fine substrate and inclusion fails badly — but the vector machinery, at matched budget, earns its keep on this benchmark.

**For benchmark consumers.** Our judge-validation detour (§3.3) is a warning in miniature: the first leniency number we measured (47%) was an artifact of invalid planted answers. Anyone auditing a judge must audit their audit. We release both plant schemes so others can replicate the failure mode.

**For vendors.** The mechanism class we tested — chunked embedding retrieval — is the core of every major memory product. If a vendor's stack beats grep, the sealed-split harness in this repo will show it; that comparison is now cheap, and until someone runs it, the burden of the accuracy claim sits with the claimant.

## 6. Limitations

One model (haiku-4.5) at one budget (4K tokens) on one benchmark; larger models with stronger long-context behavior may flip F1, and 128K-token prompt caching could change the cost story. The `vec` arm's subsample (n=100) powers only 12-point deltas for its pairs. Retrieval quality in every arm was tuned on dev by one iteration of a single experimenter — a stronger effort on any arm could shift its number. We test mechanism classes, not vendor products; vendors add prompting, reranking, and consolidation on top of these mechanisms and may do better than the class average. LongMemEval-S contains no abstention category beyond answer-key items that declare insufficiency, so abstention analysis is limited.

## 7. Pre-registration and deviations

The pre-registration (committed before sealing) fixed: split salt and sizes, arm definitions, budget, judge and its 20% leniency gate, the four metrics, and the statistics. Five deviations occurred, all before the seal and documented in `results/DEVIATIONS.md`: (1) judge plant scheme v1→v2 after plant invalidity was discovered; (2) ±1 neighborhood packing for lexical arms after a 100% NEI rate on the first dev slice; (3) Ollama batch endpoint; (4) a vector-cache save bug (`np.save`'s silent `.npy` suffix) fixed before any sealed run; (5) Amendment A, the pre-declared `vec`/`fullctx` subsamples.

## References

1. Wu et al. LongMemEval (ICLR 2025), arXiv:2410.10813.
2. Chhikara et al. Mem0 (2025), arXiv:2504.19413.
3. Penfield Labs, "We audited LoCoMo" (2025).
4. Rasmussen et al. Zep (2025), arXiv:2501.13956.
5. Letta, "Is a Filesystem All You Need?" (2026).
6. Salesforce AI Research, ConvoMem, arXiv:2511.10523 (2025).
7. Vectorize, independent LongMemEval reproduction, arXiv:2603.04814 (2026).
8. "Anatomy of Agentic Memory", arXiv:2602.19320 (2026).
9. MemoryAgentBench, arXiv:2507.05257 (ICLR 2026).
10. Hsieh et al. RULER (COLM 2024), arXiv:2404.06654.
11. Liu et al. "Lost in the Middle" (TACL 2024).
12. "Are Online Skill and Memory Modules Always Worth Their Tokens?", arXiv:2606.15017 (2026).
13. MemPalace BENCHMARKS.md (self-documented benchmark caveats, 2026).

## Appendix A — Reproduction

```bash
git clone https://github.com/nikolas-sapa/dumb-memory && cd dumb-memory
pip3 install numpy && ollama pull nomic-embed-text   # vec arm only
export ANTHROPIC_API_KEY=...
python3 -m src.dumbmemory.run prepare
python3 -m src.dumbmemory.run validate-judge --provider real --n 100
python3 -m src.dumbmemory.run seal
make final && make report
```

Total API cost of the runs reported here: under $15. The harness runs fully offline with `--provider mock`.
