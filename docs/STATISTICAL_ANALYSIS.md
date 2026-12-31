# Statistical analysis

The experimental unit is an independently seeded synthetic batch. Compute one rate per arm per seed, then average the 30 rates equally within each scenario. Reused seeds control input variation across scenarios. The independent sample size for one contrast is 30, never the number of records, arms or conditions. For each seed subtract the comparator rate from Central. Use the sample standard deviation of these differences, divided by √30, times 2.04523 (29 degrees of freedom) for a two-sided approximate 95% Student interval around the mean difference. Relative change uses the mean difference divided by the comparator mean. Zero bases are unavailable.

## Primary results under moderate errors

Levels are percentages. Dispersion and differences are percentage points.

| Outcome | Arm | Mean | Median | Sample SD |
|---|---|---:|---:|---:|
| Status correct | Basic | 95.08 | 95.00 | 1.79 |
| Status correct | Enhanced | 96.43 | 96.67 | 1.51 |
| Status correct | Central | 100.00 | 100.00 | 0.00 |
| Due missed | Basic | 9.69 | 9.48 | 3.05 |
| Due missed | Enhanced | 3.50 | 3.17 | 2.18 |
| Due missed | Central | 0.07 | 0.00 | 0.27 |

| Central minus comparator | Mean | Median | SD | 95% interval | Relative change |
|---|---:|---:|---:|---:|---:|
| Status vs Enhanced | +3.57 | +3.33 | 1.51 | +3.01 to +4.13 | +3.70% |
| Status vs Basic | +4.92 | +5.00 | 1.79 | +4.25 to +5.58 | +5.17% |
| Missed vs Enhanced | −3.43 | −3.17 | 2.17 | −4.24 to −2.62 | −97.97% |
| Missed vs Basic | −9.62 | −9.48 | 2.97 | −10.73 to −8.51 | −99.27% |
| Due uninspected vs Enhanced | −1.80 | −1.98 | 1.20 | −2.25 to −1.36 | −4.59% |

Near-zero rates are discrete and skewed. For example Central missed two of 2,884 true due opportunities in aggregate. The primary paired absolute difference is more informative than the large relative reduction. The unbounded symmetric interval in summary.csv can cross zero for a level near zero. Such a bound describes the approximation's failure at the boundary. It cannot represent a negative probability. Deterministic values have zero within-model variance. This provides no assurance about operational risk outside the model.

## Sensitivity

The outage moved the Central minus Enhanced accuracy gap by −25 points relative to moderate. Raising p to .15 moved it from +3.57 to +10.53 points. Removing only omissions raised Enhanced accuracy from 96.43% to 98.51%. Removing only transcription errors raised it to 97.85%. Basic gained more from removing transcription errors (97.67%) than omissions (97.07%). These post-pilot single-factor contrasts share seeds. Effects can interact and should not be added.

At fixed p, delayed staff recording increased Central's missed share from 0.07% to 0.67%. Cutting inspection capacity increased its uninspected share from 37.46% to 84.42% without changing identification. Doubling volume at fixed capacity raised it to 68.99%. This tests an inspection budget, not the creation or resolution of a longitudinal backlog.

The summary file retains run-level estimates, paired summaries and relative changes for all fully observed combinations. The High Basic arm had one run without candidate pairs. Its precision and corresponding paired precision summary are omitted rather than imputing accuracy. No contests means undefined conflict rate. Exploratory intervals are unadjusted for multiple comparisons. Seeds cover simulation variability only. They do not capture uncertain priors, correlated human failures, spreadsheet configuration, staffing patterns or generalizability.
