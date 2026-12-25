# SUBMISSIONS — where this paper lives and what's left

## ✅ Live now

| place | link | status |
|---|---|---|
| GitHub repo (code + artifacts + preprint) | https://github.com/nikolas-sapa/dumb-memory | public, all commits |
| GitHub Release v1.0.0 (paper.pdf attached) | https://github.com/nikolas-sapa/dumb-memory/releases/tag/v1.0.0 | live |
| GitHub Pages (paper as webpage) | https://nikolas-sapa.github.io/dumb-memory/ | live |
| Hugging Face dataset (paper.pdf + results artifacts) | https://huggingface.co/datasets/niksapa/dumb-memory-results | published, verified |
| Zenodo v2.0 (canonical, 178 KB paper) | https://doi.org/10.5281/zenodo.25624807 | published 2026-12-25; v1.0 record 25613334 is the stale 5-page draft — cite 25624807 |
| arXiv submission kit | `arxiv/dumb-memory-arxiv-submission.tar.gz` (LaTeX + figures) | ready; blocked on endorsement decision |

## ⏳ Remaining

1. **arXiv** — **HELD by decision (2026-12-25).** The kit stays ready at
   `arxiv/dumb-memory-arxiv-submission.tar.gz`. When you have an endorsement code:
   upload to cs.CL (primary) + cs.AI (cross-list), license arXiv-nonexclusive,
   GitHub link + Zenodo DOI 10.5281/zenodo.25613334 in Comments. Until then, the
   HF dataset and Zenodo DOI are the citable versions.
2. **Zenodo↔GitHub link** — add the repo (nikolas-sapa/dumb-memory) as a related identifier
   on the Zenodo record so the DOI page points here.
3. **Semantic Scholar / alphaXiv / HF Papers** — these auto-index arXiv; no manual action
   beyond submitting.

## 📌 PDF version note

The canonical paper is `paper/paper.pdf` at commit 0a0991f (7 pages, figures embedded) —
byte-identical (178,009 bytes) to the HF and Zenodo copies. A later commit (34d321a)
accidentally regressed the working-tree copy to a 5-page draft; restored 2026-12-25.
If you rebuild from `make_paper_pdf.py`, diff against the HF copy before redepositing.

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
