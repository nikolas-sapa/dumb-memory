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
