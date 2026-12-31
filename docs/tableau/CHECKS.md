# Acceptance values

[Phase 1 overview](README.md) · [Calculations](CALCULATIONS.md)

These expected values were independently calculated from synthetic CSVs. They are targets for later Tableau verification. Compare counts exactly and displayed percentages to two decimals, allowing for rounding of the final digit. Reset all filters before comparing defaults.

## Executive Overview

The insight should read “17,619 of 22,624 pending referrals (77.88%) are due or overdue on 11 October 2026.”

| Measure | Expected | Denominator or check |
|---|---:|---|
| Referrals | 50,000 | COUNT equals COUNTD of Referral ID |
| Pending | 22,624 | 45.25% of all current rows |
| Overdue | 16,913 | 74.76% of pending |
| Due today | 706 | Separate from overdue |
| Quality flags | 9,292 | 18.58% of all rows, counted once each |
| Scheduled / completed / cancelled | 12,402 / 12,468 / 2,506 | Add pending to reconcile 50,000 |
| Age 0–6 / 7–13 / 14–29 / 30+ days | 11,054 / 11,051 / 17,262 / 10,633 | All statuses |

## Clinic Operations

The preparation check recomputes each cell below from ReferralSnapshot.csv. Total rates and ages use individual referrals. Overdue rate uses pending referrals. The amber ▲ marks rates above the selected cohort’s pooled overdue rate. At the default settings B, C and D qualify. Missing documentation and missing patient ID can overlap.

| Clinic | All | Pending | Pending rate | Overdue | Overdue rate | Today | Due inclusive | Mean pending age | Pending 30+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 18,112 | 8,125 | 44.86% | 5,029 | 61.90% | 362 | 5,391 | 9.9 d | 0 |
| B | 13,882 | 6,363 | 45.84% | 4,920 | 77.32% | 198 | 5,118 | 17.4 d | 1,058 |
| C | 11,001 | 5,009 | 45.53% | 4,261 | 85.07% | 85 | 4,346 | 25.0 d | 2,060 |
| D | 7,005 | 3,127 | 44.64% | 2,703 | 86.44% | 61 | 2,764 | 31.9 d | 1,669 |
| Total | 50,000 | 22,624 | 45.25% | 16,913 | 74.76% | 706 | 17,619 | 18.4 d | 4,787 |

| Clinic | Quality flags | Docs complete | Missing docs | Duplicate rows | Pending missing docs | Pending missing ID |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 2,529 | 94.16% | 1,057 | 416 | 458 | 125 |
| B | 2,379 | 90.15% | 1,367 | 302 | 623 | 85 |
| C | 2,425 | 85.29% | 1,618 | 272 | 732 | 67 |
| D | 1,959 | 79.49% | 1,437 | 184 | 620 | 41 |
| Total | 9,292 | 89.04% | 5,479 | 1,174 | 2,433 | 318 |

**Filter tests.** Select Clinic D and Cardiology. Use each creation date separately. A dash means no pending denominator. The executive insight should show zero due or overdue on October 11 and no pending work on August 5.

| Clinic D · Cardiology | All | Pending | Overdue | Today | Quality flags | Overdue rate | Mean pending age |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-10-11 | 42 | 11 | 0 | 0 | 14 | 0.00% | 0.0 d |
| 2026-08-05 | 1 | 0 | 0 | 0 | 1 | — | — |

A missing group must never retain previous totals. Reset both snapshot dashboards. Switching to Workflow Evaluation should not inherit the clinic selection.

## Workflow Evaluation

Each row averages 30 per-seed percentages. Intervals use raw, unrounded differences. The default condition is Moderate.

| Scenario | Workflow | Status accuracy | Missed follow-up identification | Reconciliation | Uninspected due |
|---|---|---:|---:|---:|---:|
| Moderate | Basic Excel | 95.08% | 9.69% | 94.50% | 39.55% |
| Moderate | Enhanced Excel | 96.43% | 3.50% | 95.94% | 39.26% |
| Moderate | ReferralDesk | 100.00% | 0.07% | 99.68% | 37.46% |
| Outage | Basic Excel | 95.08% | 9.69% | 94.50% | 39.55% |
| Outage | Enhanced Excel | 96.43% | 3.50% | 95.94% | 39.26% |
| Outage | ReferralDesk | 75.00% | 20.78% | 74.68% | 57.30% |
| Limited | Basic Excel | 95.08% | 9.69% | 94.50% | 84.80% |
| Limited | Enhanced Excel | 96.43% | 3.50% | 95.94% | 84.77% |
| Limited | ReferralDesk | 100.00% | 0.07% | 99.68% | 84.42% |

| Moderate paired difference, ReferralDesk minus Enhanced Excel | Estimate | Approximate 95% interval |
|---|---:|---:|
| Status accuracy | +3.57 pp | +3.01 to +4.13 pp |
| Missed follow-up identification | −3.43 pp | −4.24 to −2.62 pp |
| Reconciliation accuracy | +3.74 pp | +3.16 to +4.32 pp |

**Scenario tests.** Reference should show 100% accuracy and reconciliation, 0% missed and 37.26% uninspected for all workflows. Volume should show 480 referrals per run and 68.99% uninspected for ReferralDesk. The fixed outage and capacity panels remain unchanged. Reducing the interval sheet to 29 seeds should suppress all interval estimates. Restore all seeds and Moderate before saving.
