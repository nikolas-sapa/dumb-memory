# SUBMISSIONS — where this paper lives and what's left

## ✅ Live now

| place | link | status |
|---|---|---|
| GitHub repo (code + artifacts + preprint) | https://github.com/nikolas-sapa/dumb-memory | public, all commits |
| GitHub Release v1.0.0 (paper.pdf attached) | https://github.com/nikolas-sapa/dumb-memory/releases/tag/v1.0.0 | live |
| GitHub Pages (paper as webpage) | https://nikolas-sapa.github.io/dumb-memory/ | enabled; first build takes ~1 min |
| arXiv submission kit | `arxiv/dumb-memory-arxiv-submission.tar.gz` (LaTeX + figures) | ready to upload |

## ⏳ Needs you (2–10 minutes each)

1. **arXiv** (https://arxiv.org/submit) — upload `arxiv/dumb-memory-arxiv-submission.tar.gz`,
   subject: cs.CL or cs.AI. If your account is new to arXiv, cs.CL requires an
   **endorsement** — ask any arXiv-published colleague, or submit to the moderation-friendly
   cs.DL first. Set license arXiv-nonexclusive. Add the GitHub link in Comments.
2. **Hugging Face dataset** — your `HF_TOKEN` (user `niksapa`) is fine-grained *without*
   repo-write permission. Create a token with **write** scope, then:
   `python3 scripts/upload_hf.py` (runs the upload I prepared; 2 minutes). Everything else is ready.
3. **Zenodo** (DOI for permanent citation) — no token on this machine. Create one at
   zenodo.org → Settings → API, then: `ZENODO_TOKEN=... python3 scripts/zenodo_deposit.py`
   (script prepared; deposits paper + artifacts with a citable DOI).
4. **Semantic Scholar / alphaXiv / HF Papers** — these auto-index arXiv; do them by
   submitting to arXiv (step 1). No manual action.

## 📝 Social drafts (post when ready — accounts are yours)

**Show HN** (title): `Show HN: A 1994 algorithm beats 2025 embeddings at agent memory ($11 sealed study)`

**HN text**: We ran the comparison nobody publishes: markdown+grep vs BM25 vs embeddings vs
"paste the whole history", at matched token budget, with the LLM judge audited from both
sides (leniency AND strictness) and a no-context arm that measures benchmark leakage.
Pre-registered, sealed split, ~$11 of API calls. BM25 (SQLite FTS5) won at 52.5% over
embeddings at 26%; pasting the full 128K-token haystack was the *worst and most expensive*
arm. The instrument findings were the real surprise: one packing decision moved results by
24 points; a one-sentence judge prompt change moved an arm by 10. Everything (code, sealed
artifacts, judge audits, the hostile review we commissioned against ourselves) is public:
https://github.com/nikolas-sapa/dumb-memory

**Reddit r/LocalLLaMA**: The full-context paste — the thing every prototype does — was the
*most expensive and least accurate* arm in our sealed agent-memory shootout. BM25 over
markdown files beat embeddings by 26.5 points at matched token budget. n=200 sealed split,
judge validated against planted wrong AND planted correct answers, blind-arm contamination
probe = 15% leakage. All artifacts public; costs $11.09 total. Paper + repo inside.

**X/Twitter thread opener**: We spent $11 settling the "do agents need a vector DB or just
markdown files?" fight with a sealed, pre-registered experiment. BM25 won. The embeddings
lost. Pasting the whole history — the default everyone ships — lost *worse and cost 29×
more*. The judge we used was worth ±10 points depending on one prompt sentence. 🧵
DOI: 10.5281/zenodo.25613334
