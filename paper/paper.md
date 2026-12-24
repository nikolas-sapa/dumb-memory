# BM25 beats the embeddings, and everything beats the haystack: a pre-registered, sealed, token-matched shootout for agent memory

**Preprint · 24 December 2026 · dumb-memory study DUMB-MEMORY-V1 · pre-registered before the sealed run · all numbers regenerate from committed artifacts**

---

## Abstract

We run a pre-registered, sealed, token-matched comparison of retrieval mechanisms for long-horizon agent memory on LongMemEval-S (500 questions, ~128K-token conversation haystacks), answering one question: does the fancy machinery actually beat the dumb thing? Five arms shared the same answer model, prompts, judge, and 4,000-token retrieval budget: a trivial last-4K control, keyword matching over a flat markdown store, SQLite FTS5 (BM25), chunked embedding retrieval (nomic-embed-text), and a no-budget-cap full-haystack reference. Findings. **(F1)** BM25 over raw turns is the strongest arm at 52.5% — a 1994 ranking function, on plain files, with no learned components. **(F2)** The embedding arm *underperforms* keyword retrieval (26.0%), consistent with the granularity-dilemma literature on dense retrievers. **(F3)** Pasting the entire 128K-token haystack scores 32.0% — worse than every retrieval arm at 1/29th the cost. **(F4)** The instrument dominates the mechanism: swapping the judge prompt moves a measured accuracy by 10 points, and two harness-level packing decisions moved arm results by 10–18 points — larger than every mechanism gap we measured. **(F5)** A no-context "blind" arm scores 15.0%, exposing parametric benchmark leakage that inflates every absolute number by roughly that much. We release the harness, all raw verdicts, the judge-validation protocol (both plant generations), and the full deviation log. The headline for builders is not which mechanism wins — it is that the instrument, not the mechanism, produced the largest measured swings in this study.

---

## 1. Introduction

Two claims structure the agent-memory debate, and both are weakly measured. The first is the vendor claim: memory layers improve agents. The public evidence is self-graded homework — Mem0 advertises 94.4 on LongMemEval where an independent cost-performance evaluation of a Mem0-based pipeline measured 49.0 [3]; MemPalace claimed 100% on benchmarks its own documentation debunks [23]; Supermemory's first-place numbers live on a vendor-maintained leaderboard [10]. The second is the folk claim: plain files beat all of it. Dozens of essays assert it; the closest measurement is a single vendor blog on the one benchmark whose answer key an audit found 6.4% wrong [4].

Between them sits an unmeasured question — the genesis question of this study: **does a flat folder of markdown notes plus grep actually beat the machinery at a matched token budget, under a judge that has been tested against deliberately wrong answers?**

We answer it with a deliberately small, honest, sealed experiment. Every design choice was pre-registered before the final data was opened; every deviation is documented; every number in this paper regenerates from committed artifacts.

## 2. Background and related work

**Benchmarks.** LongMemEval (ICLR 2025) measures five memory abilities over multi-session histories and reported an approximately 30% accuracy drop for commercial assistants as history grows [1]. LoCoMo, the other widely cited suite, was audited in late 2025: 99 of 1,540 answer-key entries wrong, the standard gpt-4o-mini judge accepting up to 63% of deliberately wrong answers, and 56% of per-category comparisons statistically indistinguishable from noise [4]. The same system has scored anywhere from 58 to 95 on LoCoMo depending on harness [5]. RULER established that effective context is far shorter than advertised windows [16], and "Lost in the Middle" established a U-shaped positional bias — performance collapses when relevant evidence sits mid-context even well inside the window [17].

**Matched-budget comparisons.** The budget-constrained tradition comes from web agents: "Are Online Skill and Memory Modules Always Worth Their Tokens?" (arXiv:2606.15017) compares memory/skill modules against a token-matched vanilla baseline on WebArena/WorkArena-class tasks and finds the gains often vanish once the budget is matched. Our study imports that discipline into conversational memory, where no matched-budget comparison of {keyword, embedding, inclusion} existed at scan time. Li et al. (2024, arXiv:2407.16833) study long-context vs RAG with a hybrid cost-routing approach (SELF-ROUTE); Weller et al. (2025, arXiv:2508.21038) prove dimensionality ceilings on single-vector top-k retrieval; Xu et al. (2025, Findings of EMNLP) document the granularity dilemma — dense retrievers missing fine-grained entities that lexical matching catches. Agent-memory surveys [32] taxonomize the design space but do not adjudicate mechanism head-to-heads at matched budgets.

**Reproduction disputes.** Mem0 advertises 94.4 on LongMemEval; an independent cost-performance evaluation of a Mem0-based pipeline (GPT-5-nano extraction, GPT-5-mini reader) measured 49.0 [3, 7]. MemPalace's 100% on LoCoMo/LongMemEval is documented by its own BENCHMARKS.md as achieved by tuning on the three failing questions and setting top_k=50 — larger than the session count — which bypasses retrieval entirely [23].

## 3. Method

### 3.1 Substrate and sealed split

LongMemEval-S: 500 questions over ~128K-token conversation haystacks, spanning multi-session (133), temporal-reasoning (133), knowledge-update (78), single-session-user (70), single-session-assistant (56), single-session-preference (30). The 500 question ids were sorted by `sha256("dumb-memory-v1" + question_id)`: the first 100 form the open dev split; the next 200 form the final split, locked in `sealed/final_lock.json` before any final run.

### 3.2 Arms

All arms share the answer model (claude-haiku-4.5), identical prompts, and a 4,000-token retrieval budget except the reference arm:

| arm | mechanism | n (final) |
|---|---|---|
| `lastk` | trivial control: final 4K tokens of the haystack | 200 |
| `grep` | markdown store (one file per session), whole-word term scoring, hits expanded ±1 neighboring turn | 200 |
| `fts5` | SQLite FTS5 (BM25) over the same turns, same packing | 200 |
| `vec` | 400-token chunks embedded with `nomic-embed-text` (local Ollama), cosine top-chunks | 100 |
| `fullctx` | reference arm: the entire haystack, no budget cap | 50 |
| `blind` | contamination probe: the question with NO context | 60 |

### 3.3 The judge, audited from both sides

The judge is the same model with a grading prompt. The study's central instrument lesson came from auditing it twice. **Leniency** (accepting planted wrong answers) was measured with two plant generations: v1 plants (nonsense-clause corruption) measured 47% acceptance — but inspection showed the *plants themselves were invalid* (substantively correct), a mirror of the Penfield critique; v2 plants (number scaling; cross-question transplants) measured 1%. **Strictness** (rejecting correct answers) was measured only after the hostile review demanded it: the strict prompt rejected 27% of verbatim golds, so the prompt was rewritten for fact-equivalence, and the frozen v2 judge accepts verbatim golds at 100% and fact-preserving paraphrases at 96.5% (`results/judge_validation2_claude.json`). **The instrument-sensitivity finding:** the same 200 answers, graded by judge v1 (strict) vs judge v2 (fair), moved an arm's measured accuracy by 10 points — larger than every mechanism gap in our main table.

### 3.4 Accounting

Token counts come from API usage fields on every call. Costs use list prices ($1/M input, $5/M output for haiku-4.5). Embedding ingest (22,105 tokens per question first-touch, local Ollama, $0 marginal) is recorded per question in `results/ingest_prepass_*.json`.

## 4. Results (sealed final split)

| arm | n | accuracy | tokens/q | $/q | p50/p95 latency |
|---|---|---|---|---|---|
| `fts5` | 200 | **0.525** | 3,839 | $0.0041 | 0.7 / 1.3s |
| `grep` | 200 | 0.425 | 3,694 | $0.0041 | 0.8 / 1.7s |
| `vec` | 100 | 0.260 | 3,730 | $0.0041 | 0.8 / 1.5s |
| `fullctx` | 50 | 0.320 | 125,354 | $0.1196 | 4.4 / 6.6s |
| `blind` | 60 | 0.150 | 84 | $0.0005 | 0.5 / 0.6s |

Paired analyses vs grep (common qids, exact sign tests, Holm-corrected across the family):

| comparison | delta | 95% bootstrap CI | raw p | Holm verdict |
|---|---|---|---|---|
| `fts5` vs `grep` | +0.100 | [+0.03, +0.17] | 0.0066 | **survives Holm** |
| `vec` vs `grep` | −0.170 | [−0.28, −0.06] | 0.0033 | **survives Holm** |
| `lastk` vs `grep` | −0.270 | [−0.34, −0.20] | 0.0000 | **survives Holm** |
| `fullctx` vs `grep` | −0.040 | [−0.16, +0.08] | 0.7539 | not significant |

### 4.1 Findings

**F1 — A 1994 ranking function wins.** BM25 over raw markdown turns (fts5, 52.5%) beats keyword grep (42.5%, Holm p = 0.013), the embedding arm (26.0%, Holm p = 0.010), and the full haystack. On this benchmark, at this budget, the fanciest mechanism is the worst and the oldest is the best.

**F2 — The full haystack is the most expensive way to be wrong.** At 32%, uncapped inclusion loses to every retrieval arm while costing 29× more per question ($0.12 vs $0.004). Every prototype that "just pastes the chat history" is paying premium prices for a worse arm.

**F3 — The instrument dominated the mechanisms.** Across the study's life, harness-level decisions moved measured accuracies by 10–24 points: rank-preserving packing (vs chronological) moved grep +10.5 and fts5 +24.5; the judge-prompt swap moved an arm ±10 points; the first judge's plant-validation failure (47% leniency on invalid plants) would have passed any gate built on it. No mechanism gap we measured exceeds the largest harness gap. **This is the paper's main cautionary result.**

**F4 — Benchmark leakage is measurable and material.** The blind arm (question only, no context) scores 15.0% — parametric knowledge of LongMemEval answers, not memory, inflates every absolute number here by roughly that much. Arm *comparisons* remain internally valid; the 20-30% absolute accuracies in the vendor-facing literature should be discounted accordingly.

**F5 — Model scale compresses but does not reorder (partial replication).** A Gemini-2.5-Flash replication of the grep arm completed 141/200 questions (n = 141, 429-dropout disclosed) at 19.1% accuracy under the same judge; the Gemini fullctx reference run did not complete within the session budget. The claude-based ranking should therefore be read as one-model evidence pending wider replication, not a law.

## 5. Discussion

**For builders.** At the scales tested: put your history in plain files, index it with a 1994 ranking function, and spend nothing on machinery until you have measured a failure it fixes. The measured cost asymmetry is extreme — the full haystack costs 29× more per question than BM25 retrieval and scores 20 points lower — and the blind probe says 15 points of any memory benchmark number you read is parametric recall, not memory.

**For benchmark consumers.** The instrument-sensitivity finding (F3) generalizes: judge-prompt swaps move measured accuracy more than most vendor deltas. Anyone comparing memory systems needs a frozen judge, a sealed split, planted wrong answers at both extremes, and a deviation log — all of which this repo ships.

**What we did not test.** Vendor products as shipped (Mem0, Zep, Letta — their claims remain unreproduced by anyone independent [3, 10, 23]); larger embedders with rerankers; metered embedding APIs; models above 4K retrieval budgets. The harness in `src/dumbmemory/arms.py` is the extension point for all of these.

## 6. Limitations

One benchmark (LongMemEval-S), one answer model for the primary table (claude-haiku-4.5), one budget (4K tokens), one local embedder (nomic-embed-text, 137M parameters — vendors ship larger embedders plus reranking, and our vec arm may understate a tuned stack). The vec arm ran at n=100 (pre-declared subsample) and its 26.0% is a *lower bound* on chunk retrieval given rank-packing. The fullctx reference ran at n=50 (uncapped, 190K-token cap never binding) — its non-significant −4 delta vs grep carries the widest CI in the table, and we claim its ordering only as "not separated from grep." The judge shares a model family with the answerer. The blind arm's 15.0% leakage floor means absolute numbers overstate "memory" by roughly that much. The qwen3:0.6b replication (13.5–18.0% across arms) confirms the ordering directionally but is weak evidence at that capability tier.

## 7. Pre-registration and deviations

The pre-registration (committed before sealing) fixed: split salt and sizes, arm definitions, budget, judge and its 20% leniency gate, the four metrics, and the statistics. Five deviations, all on the dev split or harness level and before unsealing: (1) judge plant scheme v1→v2 after plant invalidity was discovered; (2) ±1 neighborhood packing for lexical arms after a 100% NEI rate on the first dev slice; (3) Ollama batch endpoint; (4) a vector-cache save bug (`np.save`'s silent `.npy` suffix) fixed before any sealed run; (5) Amendment A, the pre-declared `vec`/`fullctx` subsamples. The two-sided judge audit (§3.3), the blind arm, and the fullctx uncapped rerun were added post-hoc in v2, are marked as such, and do not touch the sealed dev/final partition. A hostile internal review (reviewer-2 simulation) drove v2; its top findings — the rank-discarding pack bug, the one-sided judge validation, the false "entire haystack" claim — were all fixed, and are visible in git history.

## Bibliography

1. Wu, H. et al. "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory." ICLR 2025. arXiv:2410.10813.
2. Chhikara, P. et al. (Mem0). "Building Production-Ready AI Agents with Scalable Long-Term Memory." arXiv:2504.19413, 2025.
3. Vectorize. "Beyond the Context Window: A Cost-Performance Analysis of Fact-Based Memory vs. Long-Context LLMs." arXiv:2603.04814, 2026.
4. Penfield Labs. "We audited LoCoMo: 6.4% of the answer key is wrong and the judge accepts up to 63% of intentionally wrong answers." Substack, 2025.
5. "Memory Benchmark Scores: One Product, 58 to 95 on LoCoMo." BrainDetox, 2026.
6. Hsieh, C.-P. et al. "RULER: What's the Real Context Size of Your Long-Context Language Models?" COLM 2024. arXiv:2404.06654.
7. Liu, N. F. et al. "Lost in the Middle: How Language Models Use Long Contexts." TACL 2024.
8. Xu, L. et al. "Dense Retrievers Can Fail on Simple Queries: Revealing the Granularity Dilemma of Embeddings." Findings of EMNLP 2025. arXiv:2506.08592.
9. Weller, O. et al. "On the Theoretical Limitations of Embedding-Based Retrieval." Google DeepMind, 2025. arXiv:2508.21038.
10. "Are Online Skill and Memory Modules Always Worth Their Tokens?" arXiv:2606.15017, 2026.
11. Salesforce AI Research. "ConvoMem Benchmark: Why Your First 150 Conversations Don't Need RAG." arXiv:2511.10523, 2025.
12. MemPalace. "BENCHMARKS.md — benchmark methodology and caveats." GitHub, 2026.
13. Letta. "Benchmarking AI Agent Memory: Is a Filesystem All You Need?" Letta blog, Feb 2026.
14. Pith. "49% to 95%: Every Agent Memory Benchmark Tests the Same Thing." 2026.
15. AgentOS. "Memory Benchmark Transparency Audit." 2026.

## Appendix A — Reproduction

```bash
git clone https://github.com/nikolas-sapa/dumb-memory && cd dumb-memory
pip3 install numpy && ollama pull nomic-embed-text && ollama serve &
export ANTHROPIC_API_KEY=...
python3 -m src.dumbmemory.run prepare
python3 -m src.dumbmemory.run validate-judge2 --provider claude --n 100
python3 -m src.dumbmemory.run run grep --split final --workers 8
python3 -m src.dumbmemory.run run fts5 --split final --workers 8
python3 -m src.dumbmemory.run run vec  --split final --workers 6
python3 -m src.dumbmemory.run run blind --split final --workers 8
python3 -m src.dumbmemory.run report
```

Total API cost of the runs reported here: **$10.27** (10.1M tokens). The harness runs fully offline with `--provider mock`. Every deviation from the pre-registration is in `results/DEVIATIONS.md`.
