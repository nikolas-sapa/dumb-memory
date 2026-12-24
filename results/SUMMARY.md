# Results — sealed final split

| arm | n | acc | tok/q (in+out) | $/q | p50 s | p95 s |
|---|---|---|---|---|---|---|
| lastk | 200 | 0.255 | 3820 | $0.0041 | 0.6 | 1.2 |
| grep | 200 | 0.320 | 3785 | $0.0041 | 0.8 | 1.7 |
| fts5 | 200 | 0.280 | 3809 | $0.0041 | 0.7 | 1.3 |
| vec | 100 | 0.440 | 3736 | $0.0041 | 0.8 | 1.5 |
| fullctx | 50 | 0.200 | 118616 | $0.1196 | 4.4 | 6.6 |

## Paired analyses vs grep (primary)

- **lastk vs grep**: acc 0.255 vs 0.320, delta -0.065 CI95 [-0.135, 0.005], sign test p=0.0919 (n=200)
- **fts5 vs grep**: acc 0.280 vs 0.320, delta -0.040 CI95 [-0.105, 0.02], sign test p=0.2800 (n=200)
- **vec vs grep**: acc 0.440 vs 0.320, delta +0.120 CI95 [0.01, 0.22], sign test p=0.0428 (n=100)
- **fullctx vs grep**: acc 0.200 vs 0.360, delta -0.160 CI95 [-0.28, -0.04], sign test p=0.0386 (n=50)
