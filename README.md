# dumb-memory

**Does the fancy machinery actually beat the dumb thing?** A sealed-split, token-matched,
adversarially-judged comparison of retrieval mechanisms for long-horizon agent memory.

This repo runs the experiment proposed in the gap-discovery report *"What nobody has
actually measured in AI agent memory"* (Dec 2026): plain markdown files + grep / SQLite
FTS5 vs embedding-based vector retrieval — the mechanism class inside commercial memory
layers — at a **matched retrieval-token budget**, with the judge validated against planted
wrong answers (Penfield protocol), and tokens / dollars / latency counted for every arm.

## Design (pre-registered in [PRE-REGISTRATION.md](PRE-REGISTRATION.md))

- **Substrate:** LongMemEval-S (500 questions, ~128K-token haystacks each).
- **Sealed split:** 100 dev (open) / 200 final (hash-locked in `sealed/final_lock.json`
  before the final run) / 200 unused. Salt `dumb-memory-v1`.
- **Arms** (answer model `claude-haiku-4-5`, identical prompts, 4,000-token retrieval budget):
  | arm | mechanism |
  |---|---|
  | `lastk` | trivial control: last 4K tokens |
  | `grep` | markdown store, whole-word term scoring |
  | `fts5` | SQLite FTS5 (BM25) over turns |
  | `vec` | 400-token chunks, `nomic-embed-text` (local Ollama), cosine |
  | `fullctx` | reference arm, no budget cap, 50-question subsample |
- **Judge:** same model, strict prompt; adversarially validated on dev against 100 planted
  wrong answers (leniency gate ≤ 20%).
- **Stats (precommitted):** two-sided paired sign test + question-level bootstrap 95% CI.

## Quickstart

```bash
python3 -m src.dumbmemory.run prepare          # build markdown stores (needs data/longmemeval_s.json)
python3 -m src.dumbmemory.run validate-judge --provider real --n 100
python3 -m src.dumbmemory.run seal             # freeze final split (irreversible)
python3 -m src.dumbmemory.run run grep --split final --workers 8
python3 -m src.dumbmemory.run report           # results/SUMMARY.md
python3 -m unittest discover tests             # offline tests (mock provider)
```

Requires: `ANTHROPIC_API_KEY`, [Ollama](https://ollama.com) with `nomic-embed-text`
(for the `vec` arm; free and local), Python 3.12+, numpy. No other dependencies.

`--provider mock` runs the whole pipeline offline with a deterministic stub LLM — useful
for CI and for verifying the harness without spending anything.

## Results

Sealed final split (judge leniency 0.00 on 100 planted wrong answers; full accounting in [results/COSTS.md](results/COSTS.md)):

| arm | n | accuracy | tokens/question | $/question |
|---|---|---|---|---|
| `lastk` | 200 | 25.5% | 3,820 | $0.0041 |
| `grep` | 200 | 32.0% | 3,785 | $0.0041 |
| `fts5` | 200 | 28.0% | 3,809 | $0.0041 |
| `vec` | 100 | **44.0%** | 3,736 | $0.0041 |
| `fullctx` | 50 | 20.0% | 118,616 | $0.1196 |

`vec` vs `grep`: **+12.0 pts, CI95 [0.01, 0.22], sign test p = 0.043.**
`fullctx` vs `grep`: **−16.0 pts, p = 0.039 at 29× the cost.**
Total study spend: **$10.27**. Preprint: [paper/paper.pdf](paper/paper.pdf).

## Honest accounting

- Token counts come from API usage fields, not estimates; costs from the price constants
  in `src/dumbmemory/llm.py`; ingest (embedding) tokens are recorded separately per
  question in `results/*_ingest.json`.
- Every deviation from the pre-registration is documented in
  [results/DEVIATIONS.md](results/DEVIATIONS.md).
- Vendor memory APIs (Mem0, Zep, Letta, Supermemory) are **not** run here; this study
  tests the shared mechanism class (vector retrieval) with no vendor defaults in the way.
  `src/dumbmemory/arms.py` is the extension point.

## License

MIT
