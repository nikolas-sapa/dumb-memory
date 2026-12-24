# DEVIATIONS from PRE-REGISTRATION.md

All changes below were made **on the dev split only**, before the final split was sealed.
This file is the complete list.

1. **Judge plant scheme v1 → v2 (judge.py).** The original corruption appended a nonsense
   clause ("(but on a Tuesday)") when a gold answer had no numbers or capitalised tokens.
   Judge validation v1 measured 47% leniency — but inspection showed most "accepted"
   planted answers were substantively *correct* (the clause was irrelevant noise), i.e.
   the plants were invalid, not (only) the judge lenient. This is itself a finding:
   constructing genuinely-wrong planted answers is the same measurement problem Penfield
   Labs documented. v2 plants scale numbers or transplant a different question's
   same-type gold answer. v2 leniency: **0.00 on 100 plants** (results/judge_validation.json).

2. **Neighborhood packing for lexical arms (arms.py).** The first dev slice (n=10) showed
   a 100% "NOT ENOUGH INFORMATION" rate for `grep`: isolated turns lose their local
   dialogue context. All lexical arms (`grep`, `fts5`) now expand every hit turn by
   ±1 neighboring turn, identically. `vec` keeps its original 400-token multi-turn
   chunks (that is the mechanism as production RAG actually ships it). `lastk` was
   always contiguous. Applied before any dev-run results were looked at beyond n=10.

3. **Ollama batch endpoint (arms.py).** `_ollama_embed` moved from the single-prompt
   `/api/embeddings` endpoint to the batched `/api/embed` endpoint (64/batch). Pure
   performance change; identical model and inputs. Cache contents unchanged semantically.

4. **Vector-cache save bug (arms.py, scripts/prepass.py).** `np.save(path)` silently
   appended `.npy`, so the cache-lookup check for `<qid>.vecs.json` never matched and the
   `vec` arm would have re-embedded every question on every run. Fixed by saving through
   an explicit file handle. No results were affected (caught before any sealed run).

5. **Amendment A — `vec` subsample (PRE-REGISTRATION.md).** Measured embedding throughput
   (~13 chunks/s ≈ 2.5 questions/min on the M3 GPU; 90K chunks total) put the full
   300-question `vec` schedule at ~3 GPU-hours. Before sealing, the `vec` arm was scoped
   to the first 100 final qids in hash order (and first 50 dev qids), pre-declared in the
   pre-registration. Pairwise stats vs `vec` use common qids; power for those pairs is a
   12-point delta. All other arms keep n=200.

No other changes. Final-split question contents were never read before the sealed run.

---

## Amendments B–F (post-review, study v2)

Following an independent hostile review (hostile-critic subagent) and an independent
statistical verification (stats-verifier subagent), the following changes were made.
Items B–D change the measurement instrument; every affected number in this study is
labeled v2. v1 artifacts are preserved (final_lastk.v1judge.jsonl.bak, git history).

**Amendment B — rank-preserving packing (fatal defect fixed).** v1 packed retrieved
items in CHRONOLOGICAL order, silently discarding the scorer's ranking (a reviewer
caught this). v2 packs in rank order for all retrieval arms. Effect on the sealed
final split (claude answerer): grep 32.0%→42.5%, fts5 28.0%→52.5%, vec 44.0%→26.0%.
fullctx cap raised 120K→190K (v1 truncated the tail of every haystack; v1's
"entire haystack" claim was false); lastk is packing-invariant (answers unchanged,
re-graded only). The 18-point swing on vec between two defensible packing policies
is reported as an instrument-sensitivity finding, not hidden.

**Amendment C — judge frozen as v2 after two-sided audit.** The v1 judge prompt was
one-sidedly validated (leniency only). Two-sided audit found strictness 73% — it
rejected 27% of verbatim-or-paraphrased correct answers. Two paraphraser-prompt bugs
(one of which silently refused to rewrite at all) were found and fixed during audit;
note our own patch script printed success while replacing nothing, caught only by
per-case inspection. Frozen judge v2 (fair fact-equivalence prompt):
leniency 1% (v2 typed plants), 1% (v3 model-made near-misses), strictness 96.5%
(gold verbatim + fact-preserving paraphrases), gates ≤20%/≤35%/≥85% — ALL PASS.
All arms graded by this one frozen judge (claude-haiku-4-5). lastk v1 answers were
regraded (22/200 verdicts changed; accuracy 25.5%→15.5% — the judge prompt is worth
±10 points on an arm, reported as an instrument finding).

**Amendment D — contamination probe.** A `blind` arm (no context at all) was added:
claude-haiku-4.5 answers 15.0% of final-split questions with zero retrieved context —
parametric leakage of benchmark answers. Absolute accuracies are inflated by ~15
points; arm comparisons share the leak and remain internally valid. lastk (15.5%)
is statistically indistinguishable from blind (15.0%) — the recency control adds
nothing beyond parametric knowledge.

**Amendment E — partial multi-model replication.** gemini-2.5-flash (free tier) as a
second answerer: grep arm completed n=141 of 200 before persistent 429 quota
exhaustion; the completed subset (near-random dropout) scored 19.1% under the same
frozen claude judge vs claude's 42.5% on the same questions. gemini-2.5-flash is a
weaker memory answerer at this budget. A qwen3:0.6b (local, free) exploratory slice
(n=50, grep/fts5) was pre-declared before its run. Cross-judge agreement was
attempted (gemini as judge) but abandoned — quota.

**Amendment F — statistics.** Holm correction is now primary: fts5 vs grep (+10.0,
p_holm = 0.0132), grep vs lastk (+27.0, p_holm ≈ 0), grep vs vec (+17.0,
p_holm = 0.0100) all survive; fullctx vs grep (−4.0, p = 0.75) does not and is
reported as indistinguishable at n=50. The v1 headline (vec > grep, raw p = 0.043)
did NOT survive v2 — reported openly as an instrument artifact.
