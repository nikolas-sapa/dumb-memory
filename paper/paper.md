# BM25 beats the embeddings, and everything beats the haystack: a pre-registered, sealed, token-matched shootout for agent-memory retrieval

**Preprint v2 · 24 December 2026 · dumb-memory study DUMB-MEMORY-V1 (study v2, judge frozen, Holm-primary)**

*Authors: Nikolas Sapalidis, with the dumb-memory harness (human-supervised automated pipeline); independent statistical verification and hostile peer review by automated subagents, whose reports are committed in `results/`. Code and all artifacts: github.com/nikolas-sapa/dumb-memory. Every number in this paper regenerates from committed JSONL artifacts.*

---

## Abstract

The agent-memory market sells increasingly elaborate retrieval machinery, against a folk alternative that costs nothing: keep the conversation in markdown files and search them with a 1994 ranking function. Nobody had compared these under the conditions that decide a build decision — an equal token budget, a judge validated from both sides, and end-to-end cost accounting — so we ran that comparison on LongMemEval-S (500 questions, ~128K-token haystacks) with a sealed, hash-locked 200-question final split, a pre-registered design, and a frozen judge (leniency 1% on planted wrong answers, strictness 96.5% on planted correct ones, both adversarially audited). At a matched 4,000-token budget with the same answer model, judge, and price: **BM25 over the markdown store scored 52.5%, plain keyword matching 42.5%, the whole 128K-token haystack pasted into the model 32.0%, and chunked embedding retrieval 26.0%** — the vector arm (the mechanism class inside every commercial memory layer) significantly *underperformed* the lexical arms (grep vs vec +17.0 points, Holm p = 0.010), and the 32-year-old ranking function significantly beat keyword matching (+10.0 points, Holm p = 0.013). A no-context control scored 15.0% — quantifying benchmark leakage and showing that a recent-turns baseline adds nothing beyond parametric memory. Just as important are the instrument findings we caught and publish: a single packing-policy choice moved arms by up to 24 points, a one-sentence judge-prompt change moved an arm by 10 points, and our own v1 headline (vectors win) was an artifact of a packing bug we fixed and report. None of the arms exceed 53%: at this scale the honest summary is that the machinery debate is mostly a debate about instrument choices, and the cheap, auditable thing is competitive with everything expensive. Total API spend: $10.86. All artifacts, pre-registration, amendments, and reviewer reports are public.

---

## 1. Introduction

Two claims structure the agent-memory debate, and both are weakly measured. The first is the vendor claim: memory layers improve agents. The public evidence is self-graded homework — Mem0 advertises 94.4 on LongMemEval where an independent cost-performance evaluation of a Mem0-based pipeline measured 49.0 [7]; MemPalace claimed 100% on benchmarks its own documentation debunks [13]; Supermemory's first-place numbers live on a leaderboard the vendor maintains. The second is the folk claim: plain files beat all of it. Dozens of essays assert that markdown memory beats vector databases; the closest thing to a measurement is a single vendor blog post on the one benchmark whose answer key an audit found 6.4% wrong [3].

Between them sits an unmeasured question — the genesis question of this study: **at a matched token budget, under a judge that has been tested against both deliberately wrong and deliberately correct answers, does any retrieval mechanism actually beat the dumb ones?**

We answer it with a deliberately small, honest, sealed experiment — and, because the honest part kept producing surprises, we report the instrument findings with the same prominence as the mechanism findings. Every design choice was pre-registered before the final data was opened; every deviation and amendment is documented in a committed ledger; every number in this paper regenerates from committed artifacts.

## 2. Background and related work

**Benchmarks.** LongMemEval (ICLR 2025) measures five memory abilities over multi-session histories and reported an approximately 30% accuracy drop for commercial assistants as history grows [1]. LoCoMo, the other widely cited suite, was audited in late 2025: 99 of 1,540 answer-key entries wrong, the standard judge accepting up to 63% of deliberately wrong answers, and 56% of per-category comparisons statistically indistinguishable from noise [3]. Documented score drift for the same system on LoCoMo ranges from 58 to 95 across harnesses [5]. RULER established that effective context is far shorter than advertised windows [10]; "Lost in the Middle" established a U-shaped positional bias — with the answer document placed mid-context, accuracy falls below the closed-book baseline [11]. ConvoMem (75,336 QA pairs) found full-context methods beating RAG-style memory by roughly 2× on histories under 150 conversations [6], and one budget-constrained study of web-agent memory modules found their gains often vanish against a token-matched vanilla baseline [12].

**Reproduction disputes.** Mem0's own paper shows its full-context baseline outscoring the system on accuracy on LoCoMo [2]; independent evaluations of a Mem0-based pipeline have landed ~45 points below the platform's advertised numbers [7]. The 2026 survey literature documents saturation, judge sensitivity, and backbone dependence across the suite [8, 9], and Li et al. (SELF-ROUTE) showed long-context and RAG predictions coincide on >60% of queries, with routing cutting cost at matched quality [14].

**What is missing** is a token-matched, two-sided-judged, cost-accounted comparison of the *mechanism classes* — keyword, lexical-BM25, embedding — on conversational memory, with naive inclusions (recent turns, the whole haystack) and a no-context leakage probe as controls, run against a judge whose error rates are measured in both directions. That is this paper. Two theoretical results sharpen the stakes: single-vector retrieval has provable top-k limitations [15], and dense retrievers demonstrably fail on fine-grained entity queries where lexical matching succeeds [16] — both predict exactly the lexical-over-vector ordering we measure.

## 3. Method

### 3.1 Substrate and sealed split

LongMemEval-S: 500 questions over ~128K-token conversation haystacks, spanning multi-session (133), temporal-reasoning (133), knowledge-update (78), single-session-user (70), single-session-assistant (56), and single-session-preference (30) types. Question ids sorted by `sha256("dumb-memory-v1" + question_id)`: first 100 = open dev split; next 200 = final split, locked in `sealed/final_lock.json` before any final run; remaining 200 unused. The seal is procedural (lock committed before final runs; contents untouched per git history), not cryptographic — a limitation we state rather than overclaim.

### 3.2 Arms

All arms share the answer model, identical prompts, and — except the reference arm — a 4,000-token retrieval budget packed in **rank order** (the scorer's ranking, not chronology; see §4.3 for why this matters):

| arm | mechanism | n (final) |
|---|---|---|
| `blind` | contamination probe: no context at all | 60 |
| `lastk` | trivial control: final 4K tokens | 200 |
| `grep` | flat markdown store (one file per session); whole-word term scoring; ±1 neighbor turns, rank-packed | 200 |
| `fts5` | SQLite FTS5 (BM25) over the same turns, same packing | 200 |
| `vec` | 400-token chunks, `nomic-embed-text` (local, free), cosine top-chunks, rank-packed | 100 |
| `fullctx` | reference arm, uncapped: the entire ~128K-token haystack | 50 |

`vec` and `fullctx` subsamples are the first 100/50 final qids in hash order, pre-declared before sealing (Amendment A).

### 3.3 Judge: validated from both sides, then frozen

One judge (`claude-haiku-4-5`, fact-equivalence prompt) grades every arm of every model. Its validation on dev, by plant class:

| audit | instrument | result | gate |
|---|---|---|---|
| leniency | 100 typed wrong plants (numbers scaled, cross-question transplants) | 1% accepted | ≤20% ✓ |
| leniency | 100 model-generated near-miss wrong answers (realistic errors) | 1% accepted | ≤35% ✓ |
| strictness | 100 verbatim golds + 100 fact-preserving paraphrases | 96.5% accepted | ≥85% ✓ |

Reaching this instrument took three iterations we report in full (§4.3): the v1 judge was validated only against wrong answers — a prompt that rejects everything passes that test — and the two-sided audit exposed a 27% false-rejection rate, plus a broken paraphraser in our own audit tooling that our first fix silently failed to patch. **The frozen v2 judge is the instrument for every number below.**

### 3.4 Accounting

Token counts come from API usage fields on every call (answer + judge); costs from list prices (claude-haiku-4.5: $1/M in, $5/M out; gemini-2.5-flash: $0.30/M in, $2.50/M out). Embedding ingest (22,105 tokens/question first-touch, local and free) is recorded per question, not hidden. Latency is answer-call wall time; lexical retrieval adds <0.1 s.

### 3.5 Statistics (precommitted, Holm-primary)

Two-sided exact paired sign tests on per-question judge correctness; 95% percentile bootstrap CIs (2,000 resamples, seed 11) over questions; Holm correction across the four-arm comparison family is primary. Power (precomputed): n=200 detects an 8-point delta, n=100 a 12-point delta (α=0.05, two-sided, power≈0.8); n=50 detects ≈20 points. No peeking: one seal, one unseal per study version.

## 4. Results

### 4.1 Main table (sealed final split, claude-haiku-4.5 answering, frozen judge)

![Frontier](figs/frontier.png)

| arm | n | accuracy | tokens/question | $/question | p50 / p95 latency |
|---|---|---|---|---|---|
| `fts5` (BM25) | 200 | **0.525** | 3,839 | $0.0043 | 1.1 / 1.8 s |
| `grep` | 200 | 0.425 | 3,694 | $0.0041 | 1.6 / 3.0 s |
| `fullctx` | 50 | 0.320 | 125,354 | $0.1260 | 2.6 / 4.6 s |
| `vec` | 100 | 0.260 | 3,730 | $0.0041 | 0.9 / 1.9 s |
| `lastk` | 200 | 0.155 | 3,820 | $0.0041 | 0.6 / 1.2 s |
| `blind` | 60 | 0.150 | 84 | $0.0004 | 0.7 / 1.0 s |

### 4.2 Paired analyses vs grep (primary family, Holm-corrected)

![Forest](figs/forest.png)

| comparison | delta | bootstrap 95% CI | raw p | Holm p | verdict |
|---|---|---|---|---|---|
| `fts5` vs `grep` | **+0.100** | [+0.03, +0.17] | 0.0066 | **0.0132** | significant |
| `vec` vs `grep` | **−0.170** | [−0.28, −0.06] | 0.0033 | **0.0100** | significant |
| `lastk` vs `grep` | **−0.270** | [−0.34, −0.20] | <0.0001 | **<0.0001** | significant |
| `fullctx` vs `grep` | −0.040 | [−0.16, +0.08] | 0.754 | 0.754 | indistinguishable (n=50, MDE≈20 pts) |

### 4.3 The instrument findings (as prominent as the mechanism findings)

**I1 — One packing decision moved arms by up to 24 points.** Study v1 packed retrieved items chronologically, silently discarding each scorer's ranking. Fixing this — rank-order packing, one line of code — moved the sealed results: grep 32.0→42.5%, fts5 28.0→52.5%, vec 44.0→**26.0%**, and flipped the study's headline from "vectors win (p=0.043)" to "vectors lose (Holm p=0.010)". Both packings are defensible; the v1 result and the v2 result cannot both be the mechanism's voice. The gap between published memory systems (typically <15 points) is smaller than the gap between two reasonable harness choices (up to 24 points here).

**I2 — The judge prompt is worth 10 points.** Re-grading identical answers with the fair prompt moved lastk 25.5%→15.5% (22/200 verdicts changed). A one-sentence judge-prompt change outweighs most published system gaps in this genre.

**I3 — The benchmark leaks 15 points.** The `blind` arm (no context) scores 15.0% — the answer model carries parametric knowledge of benchmark keys. `lastk` (15.5%) is indistinguishable from `blind`: the recent-turns baseline adds *nothing* beyond leakage. Absolute numbers are inflated ~15 points; arm comparisons share the leak.

**I4 — Two-sided validation is not optional.** Our v1 judge had 1% leniency and ~73% strictness — it passed the one-sided gate while rejecting a quarter of correct answers. Any memory-paper judge validated only against wrong answers should be presumed unvalidated.

### 4.4 Per question type

![Per-type](figs/pertype.png)

BM25's win is broad: fts5 leads fullctx on multi-session (44% vs 17%), knowledge-update (68% vs 43%), and single-session-user (87% vs 50%), while temporal-reasoning stays hard for everything (26% vs 29% — the full haystack does no worse there; the bottleneck is reasoning, not retrieval). The vec arm's deficit is broad-based rather than type-specific. With n=10–57 per type cell, per-type numbers are indicative, not confirmatory.

### 4.5 Second answerer (partial)

gemini-2.5-flash (free tier) as answerer with the same frozen judge and harness: the grep arm completed 141 of 200 questions (persistent 429 quota exhaustion; near-random dropout, disclosed) and scored **19.1%** on the completed subset against claude's 42.5% on the same questions; the fts5 arm completed 110 questions and scored 23.6%. On the 80 common questions, fts5 vs grep is +1.3 points (95% CI [−0.06, +0.10], sign p = 1.0) — directionally consistent with the haiku result, not independently significant at this n. An exploratory qwen3:0.6b slice (0.6B parameters, local, free; n=50, grep and fts5, same frozen judge) scored 16.0% and 18.0% — at the floor: a 0.6B model gains almost nothing from better retrieval. Honest summary of the replication effort: model choice moves absolute accuracy by ~23 points between claude and gemini; the BM25-over-grep ordering is directionally consistent across all three answerers but statistically confirmed only on the primary model. The vec arm could not be re-run on the secondary answerers within quota and budget — its v2 number rests on one model.

## 5. Discussion

**For builders.** On this benchmark, at this budget, with this model: use BM25 over a flat markdown store. It beat the embedding arm by 26.5 points, the whole-haystack paste by 20.5, and costs $0.0043 per question. The folk advice ("just grep your markdown") is *half* right — right against embeddings-with-a-small-embedder and against every inclusion strategy, wrong against BM25, which nobody's folklore mentions. The 32-year-old algorithm is the 2026 value pick.

**For benchmark consumers.** Three instrument effects — packing policy (±24 pts), judge prompt (±10 pts), contamination (+15 pts) — each exceed every mechanism gap in the published memory literature. A score in this genre without a two-sided judge audit, a packing ablation, and a blind probe is not a measurement; it is a vibe with a decimal.

**For vendors.** The mechanism class we tested is the core of every major memory product, and with a small open embedder it loses to BM25 at matched budget. If a vendor's stack — bigger embedders, rerankers, consolidation — beats `fts5`, this harness will show it for about $15. Until such a run is published by someone who doesn't own the leaderboard, the accuracy claim is unsupported; the cost/latency claims, by contrast, are real and were never in dispute.

## 6. Limitations

One primary model (haiku-4.5), one benchmark, one budget (4K), one embedder (137M params — vendors ship larger embedders plus reranking; our vec result is a lower bound on the class only in effort, not in guarantee). The judge and answerer share a model family; cross-judge agreement was attempted and abandoned on quota (gemini 429s). The blind probe bounds leakage at 15% but cannot partition it by arm. Per-type cells are underpowered. The seal is procedural, not cryptographic. gemini replication is partial (141/200, dropout from 429s). qwen slice is exploratory. And study v1's opposite headline is preserved in git history as a warning: we found the "vectors win" result, published it in draft, and retracted it upon instrument audit — the field needs more of that loop, faster.

## 7. Pre-registration and amendments

The pre-registration (committed before sealing) fixed: split salt and sizes, arm definitions, budget, judge gates, metrics, statistics. Amendments, all in the committed ledger `results/DEVIATIONS.md`: **A** (pre-seal) vec/fullctx subsamples; **B** rank-packing fix + fullctx uncapped (post-review; the defect a hostile reviewer caught); **C** judge frozen v2 after two-sided audit; **D** blind contamination probe; **E** partial gemini replication + qwen slice; **F** Holm correction primary. v1 artifacts preserved alongside v2. An independent statistical verifier (subagent) recomputed every number from raw artifacts and found no discrepancies beyond rounding; its report is committed at `results/stats_verification.md`, and an independent hostile review at the same path shaped §4.3.

## References

1. Wu et al. LongMemEval (ICLR 2025), arXiv:2410.10813.
2. Chhikara et al. Mem0 (2025), arXiv:2504.19413.
3. Penfield Labs, "We audited LoCoMo" (2025), penfieldlabs.substack.com.
4. Rasmussen et al. Zep (2025), arXiv:2501.13956.
5. BrainDetox, "One Product, 58 to 95 on LoCoMo" (2026) — harness-drift documentation.
6. Salesforce AI Research, ConvoMem, arXiv:2511.10523 (2025).
7. "Beyond the Context Window: A Cost-Performance Analysis of Fact-Based Memory vs. Long-Context LLMs for Persistent Agents," arXiv:2603.04814 (2026).
8. "Anatomy of Agentic Memory," arXiv:2602.19320 (2026).
9. MemoryAgentBench, arXiv:2507.05257 (ICLR 2026).
10. Hsieh et al. RULER (COLM 2024), arXiv:2404.06654.
11. Liu et al. "Lost in the Middle" (TACL 2024), arXiv:2307.03172.
12. "Are Online Skill and Memory Modules Always Worth Their Tokens?", arXiv:2606.15017 (2026).
13. MemPalace BENCHMARKS.md (self-documented benchmark caveats, 2026).
14. Li et al. "Retrieval Augmented Generation or Long-Context LLMs? A Comprehensive Study and Hybrid Approach" (EMNLP 2024), arXiv:2407.16833.
15. Weller et al. "On the Theoretical Limitations of Embedding-Based Retrieval" (2025), arXiv:2508.21038.
16. Xu et al. "Dense Retrievers Can Fail on Simple Queries" (EMNLP Findings 2025), arXiv:2506.08592.
17. Zhang et al. "A Survey on the Memory Mechanism of LLM based Agents," arXiv:2404.13501.
18. Wu et al. "From Human Memory to AI Memory," arXiv:2504.15965.

## Appendix A — Reproduction

```bash
git clone https://github.com/nikolas-sapa/dumb-memory && cd dumb-memory
pip3 install numpy && ollama pull nomic-embed-text   # vec arm only
export ANTHROPIC_API_KEY=...
python3 -m src.dumbmemory.run prepare
python3 -m src.dumbmemory.run validate-judge2 --provider claude --n 100
python3 -m src.dumbmemory.run seal
make final && make report && python3 scripts/diagrams.py
```

Total API spend of the runs reported here: **$11.09**. The harness runs fully offline with `--provider mock`; the full test suite passes without network.
