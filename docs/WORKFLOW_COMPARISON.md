# Controlled workflow comparison

Mean percentages across 30 paired synthetic runs per condition. Missed means due but absent from the queue. Uninspected includes missed. Each cell gives Basic / Enhanced / Central.

| Condition | Correct status | Missed | Uninspected |
|---|---:|---:|---:|
| Reference | 100.00 / 100.00 / 100.00 | 0.00 / 0.00 / 0.00 | 37.26 / 37.26 / 37.26 |
| Low | 99.04 / 99.32 / 100.00 | 2.00 / 0.65 / 0.00 | 37.73 / 37.70 / 37.29 |
| Moderate | 95.08 / 96.43 / 100.00 | 9.69 / 3.50 / 0.07 | 39.55 / 39.26 / 37.46 |
| High | 85.90 / 89.47 / 100.00 | 27.57 / 10.74 / 0.11 | 42.94 / 42.16 / 37.65 |
| Volume | 95.02 / 96.48 / 100.00 | 9.95 / 3.76 / 0.02 | 69.79 / 69.72 / 68.99 |
| Delayed | 95.08 / 96.43 / 100.00 | 10.18 / 4.03 / 0.67 | 40.64 / 40.60 / 39.03 |
| Concurrent | 95.08 / 96.43 / 100.00 | 9.66 / 3.75 / 0.07 | 39.48 / 39.26 / 37.46 |
| Outage | 95.08 / 96.43 / 75.00 | 9.69 / 3.50 / 20.78 | 39.55 / 39.26 / 57.30 |
| Limited | 95.08 / 96.43 / 100.00 | 9.69 / 3.50 / 0.07 | 84.80 / 84.77 / 84.42 |
| Offline | 100.00 / 100.00 / 75.00 | 0.00 / 0.00 / 20.71 | 37.26 / 37.26 / 57.20 |
| NoSkip | 97.07 / 98.51 / 100.00 | 7.91 / 1.44 / 0.07 | 38.83 / 38.72 / 37.46 |
| NoTypo | 97.67 / 97.85 / 100.00 | 7.52 / 2.21 / 0.07 | 38.19 / 38.12 / 37.46 |

## Moderate condition

Rates are percentages. Other entries are counts per batch or measured durations.

| Measure | Basic | Enhanced | Central |
|---|---:|---:|---:|
| stale_rate (%) | 2.333 | 2.153 | 0.000 |
| reconciliation (%) | 94.500 | 95.944 | 99.681 |
| missing_recall (%) | 93.331 | 97.948 | 100.000 |
| precision (%) | 79.659 | 79.103 | 79.437 |
| recall (%) | 28.333 | 29.167 | 30.278 |
| audit (%) | 90.922 | 93.211 | 100.000 |
| delay (hours) | 3.406 | 2.773 | 0.000 |
| actions | 816.800 | 587.467 | 124.867 |
| interventions | 11.833 | 16.333 | 0.000 |
| quality_open | 0.033 | 0.200 | 0.300 |
| followup_open | 29.967 | 35.733 | 36.533 |
| false_alerts | 3.167 | 2.967 | 0.467 |

## Held-out pair results

Mean per 1,200 referrals. W is a day window, S a score threshold. Percentages average run-level ratios.

| Rule | Precision % | Recall % | F1 % | FP | FN | Reviews |
|---|---:|---:|---:|---:|---:|---:|
| W0 | 81.07 | 31.06 | 44.70 | 4.37 | 41.37 | 23.00 |
| W1 | 77.49 | 48.94 | 59.79 | 8.60 | 30.63 | 37.97 |
| W3 | 73.38 | 71.11 | 72.10 | 15.60 | 17.33 | 58.27 |
| W7 | 66.70 | 80.33 | 72.76 | 24.33 | 11.80 | 72.53 |
| S6 | 65.11 | 84.22 | 73.38 | 27.27 | 9.47 | 77.80 |

[Metric definitions and assumptions](MILESTONE_5.md)
