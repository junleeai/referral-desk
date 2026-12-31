# Duplicate detection experiment

Keep the operational same-day rule unchanged. Evaluate each unordered referral pair once. A repeated delivery of the same referral ID is an ingestion replay and never a second referral. Precision is TP/(TP+FP), recall is TP/(TP+FN), F1 is 2TP/(2TP+FP+FN). Review burden counts all predicted pairs, independent of how many rows the operational queue would show.

## Leakage controls and model choice

Separate seeds produce ten development and thirty test sets of 1,200 records, each with 60 true repeat pairs and 60 legitimate same-patient pairs. All members of a patient family remain in one set. Patient IDs have disjoint seed namespaces, checked programmatically. Referral IDs are random local keys and only identify outputs. The inference routine receives rows and a rule, never the answer key. Neither ID magnitude, source order, status nor update time contributes to the score. No learned model is justified by this small set of handcrafted patterns.

The [protocol](EXPERIMENTAL_DESIGN.md) fixes the scoring weights. Mean development F1 for thresholds 5–9 was 70.9%, 72.7%, 69.1%, 59.4% and 35.0%. The lowest threshold reached 91% recall but also averaged 39.4 false alarms per batch. Threshold 6 won on mean F1 before the test loop began. W0 is the original exact rule. W1, W3 and W7 relax only the date. S6 requires a score of at least six within the matching patient block.

## Held-out evidence

Rates are means across 30 runs. Error counts are totals across 1,800 true pairs. Times are median Python inference milliseconds per 1,200 referrals including patient grouping and excluding generation and scoring.

| Rule | Precision | Recall | F1 | TP | FP | FN | Extra reviews per run vs W0 | ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W0 | 81.07% | 31.06% | 44.70% | 559 | 131 | 1,241 | 0 | 0.304 |
| W1 | 77.49% | 48.94% | 59.79% | 881 | 258 | 919 | 14.97 | 0.300 |
| W3 | 73.38% | 71.11% | 72.10% | 1,280 | 468 | 520 | 35.27 | 0.300 |
| W7 | 66.70% | 80.33% | 72.76% | 1,446 | 730 | 354 | 49.53 | 0.300 |
| S6 | 65.11% | 84.22% | 73.38% | 1,516 | 818 | 284 | 54.80 | 0.315 |

![Pair detection performance and burden](screenshots/study-matching.png)

S6 added 957 true positives and 687 false positives over exact. Its paired mean F1 advantage over W7 was 0.61 percentage points with an approximate 95% interval of −0.48 to +1.70. There is little evidence for preferring it to W7 on F1 alone. A three-day review-only trial would reduce burden relative to S6. Never automatically merge records based on these results.

## Shortcut audit

Every pair uses a shared underlying patient, but only half the two-record families are duplicates. Same-day matches still produced 131 false positives. A total of 102 true pairs were unreachable after missing IDs, placing an upper bound of 94.33% on recall under this block. Randomly assigned code tokens are weak artificial evidence, and shared token probabilities are deliberately different by family type. Even the gap direction could leak structure if order were used. The rule uses absolute gaps. There are no larger families, ID collisions between patients, destination hierarchies or adjudicator disagreements. This synthetic prior can inflate or depress precision. Thresholds should not be transferred without new validation. The [seed 42 results](MILESTONE_1_REPORT.md) use a different generator and remain intact.
