# Where should a manager look first?

Independent simulation, seed 42, baseline only, 11 October 2026. All counts below refer to referrals. The proposed actions are tests for a fictional workflow. There are no measured staff outcomes or financial benefits.

## Volume and overdue share point to different queues

| Clinic | Pending | Overdue | Overdue / pending | Mean pending age | Any flag / total |
|---|---:|---:|---:|---:|---:|
| A | 8,125 | 5,029 | 61.90% | 9.95 d | 2,529 / 18,112 |
| B | 6,363 | 4,920 | 77.32% | 17.37 d | 2,379 / 13,882 |
| C | 5,009 | 4,261 | 85.07% | 25.01 d | 2,425 / 11,001 |
| D | 3,127 | 2,703 | 86.44% | 31.94 d | 1,959 / 7,005 |

A would require the most reviews of overdue records. D has the highest proportion past due. Use volume to size a simulated work queue and compare similarly aged cases before investigating process differences. In the common 0–20 day window, A has 5,022 overdue out of 8,118 pending (61.86%) and D has 600 out of 1,024 (58.59%). The order reverses. This restriction still leaves different distributions within the window.

The generator uses clinic-specific base age ceilings of 20, 35, 50 and 65 days, with possible extra days for shifted pairs. No baseline staff actions override the seven-day default. Age alone determines overdue status within the pending population. Consequently, these comparisons cannot rank staff performance.

## Older pending volume is concentrated

Of 22,624 pending, 12,611 (55.74%) are at least 14 days old and 4,787 (21.16%) are at least 30 days old. C contributes 2,060 of the latter, D 1,669 and B 1,058. Test a separate oldest-first administrative review list and monitor coverage of newer items. These are elapsed days since creation. The synthetic window explains why A contributes none at 30 days. No observed transition or contact history establishes a delay cause.

## Specialty demand is broad

Dermatology contributes 5,717 pending (25.27%), Cardiology 5,701, Orthopedics 5,636 and Neurology 5,570 (24.62%). The spread is only 147 referrals. Evaluate a shared queue before designing specialty-specific staffing rules. The generator samples specialties uniformly and supplies no handling times. Similar volumes may require very different effort.

## Documentation and identification need separate checks

Missing documents affect 5,479 of the 9,292 flagged referrals (58.96%). C has the most incomplete records at 1,618 of 11,001 (14.71%). D has the highest proportion at 1,437 of 7,005 (20.51%). Test an intake completeness checklist and monitor volume as well as rate. The four missing-document probabilities are deliberately set at 6%, 10%, 15% and 21%. Flags overlap and cannot identify which documents are missing.

Among the 16,913 overdue records, 3,155 have at least one issue, 1,913 lack complete documents and 240 lack a patient ID. The last group cannot use the application's normal contact action. Route those synthetic cases for identifier review separately. Missing data and overdue status can coincide without one causing the other. The duplicate rule also flagged 300 false-positive rows in [Milestone 1](MILESTONE_1_REPORT.md), so retain human review.

## Reproduction

Read the baseline clinic, specialty and aging CSVs. Divide pending_days by pending for the means. For the intersections use baseline operations.csv, with these SQL equivalents during the isolated build.

```sql
select clinic, sum(overdue), sum(pending)
from analytics.mart_operations where age_days between 0 and 20 group by clinic;

select clinic, sum(pending)
from analytics.mart_operations where age_days >= 30 group by clinic;

select sum(flagged), sum(documents), sum(missing_id)
from analytics.mart_operations where overdue=1;
```
