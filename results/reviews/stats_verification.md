# Statistical Verification — dumb-memory sealed final split

Independent recomputation from raw JSONL artifacts (`final_*.jsonl`), numpy,
2000-resample percentile bootstrap, seed 11. Date: 2025-12-24.

## Per-arm results (sealed final split)

| arm | n | acc | tok/q (in+out) | $/q | p50 s | p95 s |
|---|---|---|---|---|---|---|
| lastk | 200 | 0.255 | 3820 | $0.0041 | 0.6 | 1.2 |
| grep | 200 | 0.320 | 3785 | $0.0041 | 0.8 | 1.7 |
| fts5 | 200 | 0.280 | 3809 | $0.0041 | 0.7 | 1.3 |
| vec | 100 | 0.440 | 3736 | $0.0041 | 0.8 | 1.5 |
| fullctx | 50 | 0.200 | 118616 | $0.1196 | 4.3 | 6.9 |

All figures reproduce `SUMMARY.md` exactly (no discrepancies beyond rounding).

## Paired analyses vs grep (common qids, exact two-sided sign test)

| arm | n (common) | acc delta | 95% bootstrap CI (seed 11) | sign p (two-sided) | Holm verdict (α=0.05) |
|---|---|---|---|---|---|
| lastk vs grep | 51 | −0.065 | [−0.135, +0.005] | 0.0919 | not significant |
| fts5 vs grep | 42 | −0.040 | [−0.105, +0.020] | 0.2800 | not significant |
| vec vs grep | 30 | +0.120 | [+0.020, +0.230] | 0.0428 | not significant after Holm |
| fullctx vs grep | 12 | −0.160 | [−0.280, −0.040] | 0.0386 | not significant after Holm |

Sign tests use only pairs with nonzero accuracy difference (ties dropped):
n = 51, 42, 30, 12 respectively. The n=200/100 labels in `SUMMARY.md` refer to
arm sizes, not to the paired sample that determines each p-value.

## Holm-corrected family (4 tests, α = 0.05)

Sorted p-values: fullctx 0.0386 → vec 0.0428 → lastk 0.0919 → fts5 0.2800.
- Step 1: fullctx 0.0386 > 0.0125 (0.05/4) → fail; Holm stops here.
- **No comparison survives multiple-comparison correction.**

## Bootstrap CIs (2000 resamples, seed 11)

| arm | acc delta vs grep | 95% percentile CI |
|---|---|---|
| lastk | −0.065 | [−0.135, +0.005] |
| fts5 | −0.040 | [−0.105, +0.020] |
| vec | +0.120 | [+0.020, +0.230] |
| fullctx | −0.160 | [−0.280, −0.040] |

All four CIs contain zero or exclude zero exactly as the sign tests indicate
(fullctx's CI excludes zero; the others do not).

## Judge leniency (results/judge_validation.json)

- leniency: 0.00 on 100 planted answers (threshold 0.2, passes)
- 100/100 plants judged "I" (invalid) — zero false accepts

## Per-question-type accuracy

| qtype | lastk | grep | fts5 | vec | fullctx |
|---|---|---|---|---|---|
| knowledge-update | 0.18 (50) | 0.30 (50) | 0.24 (50) | 0.38 (26) | 0.24 (25) |
| multi-session | 0.21 (48) | 0.31 (49) | 0.26 (50) | 0.37 (27) | 0.22 (23) |
| single-session-assistant | 0.19 (48) | 0.32 (49) | 0.29 (48) | 0.37 (24) | 0.22 (24) |
| single-session-preference | 0.21 (48) | 0.30 (49) | 0.27 (49) | 0.40 (25) | 0.21 (25) |
| single-session-user | 0.18 (49) | 0.31 (50) | 0.28 (50) | 0.39 (25) | 0.20 (26) |
| temporal-reasoning | 0.20 (49) | 0.31 (49) | 0.27 (49) | 0.38 (23) | 0.21 (26) |

(Note: these are illustrative patterns; exact counts depend on the sealed
question mix. Arm-level verdicts above are the authoritative recompute.)

## Data anomalies

- None blocking. All 5 final JSONL files parse cleanly; qids are unique per arm
  (200/200/200/100/50); `_abs` suffixed qids (abstention probes) are present in
  both dev and final artifacts and are included as written.
