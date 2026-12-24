# PRE-REGISTRATION — dumb-memory

**Frozen before any final-split data was touched. This file is committed to git before the
final run and must not be edited afterwards. Any post-hoc change must be documented in
results/DEVIATIONS.md.**

## Thesis

Does a flat folder of markdown notes plus grep/FTS — the "dumb thing" — match or beat
embedding-based vector retrieval (the core machinery inside commercial memory layers) at a
matched retrieval-token budget on long-horizon conversational-memory QA, under an
adversarially validated judge, with the token bill counted end to end?

## Substrate

LongMemEval-S (xiaowu0162/longmemeval, file `longmemeval_s`), 500 questions. Answer model,
prompt, judge, and retrieval-token budget are identical across arms.

## Sealed split

- Salt: `dumb-memory-v1`
- Sort all 500 `question_id`s by `sha256(salt + question_id)`.
- **Dev:** first 100 (open; used for judge validation, prompt checks, debugging).
- **Final:** next 200 (SEALED: lock file `sealed/final_lock.json` records the qid list and
  its sha256; committed to git before the final run; final question contents must not be
  read by any human or process before the final run starts).
- Remaining 200: unused.

## Arms (all share answer model `claude-haiku-4-5`, identical prompts, retrieval budget B = 4,000 tokens unless noted)

1. `lastk` — trivial control: the final 4,000 tokens of the haystack.
2. `grep` — markdown store, one file per session; score each turn by case-insensitive
   whole-word query-term matches; top turns to budget, chronological order.
3. `fts5` — markdown store indexed in SQLite FTS5; BM25 ranking; top turns to budget.
4. `vec` — 400-token chunks embedded with `nomic-embed-text` (Ollama, local); cosine
   top chunks to budget, chronological order.
5. `fullctx` — REFERENCE ARM, not budget-matched: the entire haystack. Run on a fixed
   50-question subsample of the final split (first 50 qids in the same hash order),
   pre-registered here because a 128K-token haystack makes ~$0.13/question.

## Judge

`claude-haiku-4-5`, strict prompt (correct only if the answer matches the key on all
specifics; partial or vague = incorrect). **Adversarial validation on dev only** (Penfield
protocol): 100 planted wrong-but-topically-adjacent answers; judge leniency = fraction
accepted. Leniency must be measured and reported; if leniency > 20%, a second stricter
judge prompt is selected on dev and the final numbers use it.

## Answer prompt (identical across arms)

System: "You answer questions about a user's conversation history using ONLY the provided
context. Quote no more than one sentence. If the context does not contain the answer,
reply exactly: NOT ENOUGH INFORMATION."

## Metrics (reported for every arm, no exceptions)

1. Accuracy on the sealed final split (judge score, leniency-corrected estimate reported
   alongside: acc − leniency × acc, with the raw number also shown).
2. Tokens per question: prompt input tokens + output tokens (from API usage), plus
   amortized ingest (embedding) tokens for `vec`.
3. US dollars per question at list prices recorded in `results/COSTS.md`.
4. Latency p50/p95 per question (retrieval + answer).

## Statistics (precommitted)

- Primary: two-sided paired sign test on per-question judge correctness, each primary arm
  vs each of {grep, fts5, lastk} on the full final-200.
- **Amendment A (before sealing; reason recorded in results/DEVIATIONS.md):** measured
  local embedding throughput (~13 chunks/s on this M3 GPU) makes the `vec` arm on all 200
  final questions a ~3-hour GPU job. `vec` therefore runs on the **first 100 final qids
  in the same hash order** (`VEC_SUBSAMPLE_N = 100`), and on the first 50 dev qids.
  Pairwise statistics between `vec` and other arms use the common qids (n≈100); power
  statement for those pairs is a 12-point delta at α=0.05, power ≈ 0.8. All other arms
  keep n=200.
- Secondary: 95% percentile bootstrap CI on the accuracy delta, resampling questions
  (2,000 resamples).
- Power: n=200 detects an 8-point true delta at α=0.05, power ≈ 0.8 (one-sided p=0.5 vs
  0.58). Deltas smaller than 8 points may be honestly reported as underpowered.
- No peeking: the final split is opened exactly once, after `sealed/final_lock.json` is
  committed and the harness passes its offline tests. All arms run from the same frozen
  code commit.

## What is NOT tested here (scope)

Vendor memory APIs (Mem0, Zep, Letta, Supermemory) require per-vendor harnesses with
non-comparable defaults; this study tests the *mechanism class* (vector retrieval) that
they share. Vendor adapters are left as an extension point (`src/dumbmemory/arms/`).
LongMemEval-S contains no abstention-category questions, so the abstention sub-analysis
from the gap report is out of scope here.
