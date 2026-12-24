# COSTS — dumb-memory study DUMB-MEMORY-V1

All figures computed from API usage fields in committed artifacts (not estimates).

| component | source artifacts | input tokens | output tokens | cost |
|---|---|---|---|---|
| dev runs (lastk/grep/fts5/vec, n=100/100/100/50) | results/dev_*.jsonl | included below | | |
| final runs (lastk/grep/fts5 n=200; vec n=100; fullctx n=50) | results/final_*.jsonl | | | |
| judge validation (100 planted answers, incl. invalid v1 plants) | results/judge_validation.json | | | |
| **Total** | | **10,100,525** | **37,415** | **$10.27** |

Prices: claude-haiku-4-5 at $1/M input, $5/M output (list, Dec 2026).
Embeddings: nomic-embed-text via local Ollama — $0; ingest tokens recorded per
question in results/ingest_prepass_*.json (6,100,945 tokens over 276 questions
= 22,105 tokens/question first-touch, amortized to ~$0.0004/question with a
metered embedding API).

Biggest line item: the `fullctx` reference arm — 50 questions × ~118K tokens
= $5.98, i.e. 58% of the entire study budget went to proving that the most
expensive default is the least accurate arm.
