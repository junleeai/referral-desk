# Milestone 5 · Controlled workflow evaluation

**Result.** With the hypothetical moderate error rates and a working feed, Central kept all source statuses current and missed 0.07% of due referrals. Enhanced missed 3.50% and Basic missed 9.69%. The most consequential counterexample was an integration outage. Central then missed 20.78% while Enhanced still missed 3.50%. Under error-free conditions all three agreed. These comparisons describe a synthetic experiment only.

![Comparison of status errors, missed due work and inspection capacity](screenshots/study-comparison.png)

## What was measured

Twelve conditions × 30 paired batches × three workflows yielded 1,080 observations. Ten conditions were in the original protocol and two were exploratory follow-ups. A normal batch has 240 referrals and high volume has 480. Thirty seeds were reused across conditions. The [design](EXPERIMENTAL_DESIGN.md) defines hypothetical probabilities, time ordering and the independent key. No input came from an employer.

| Moderate condition, mean per run | Basic | Enhanced | Central |
|---|---:|---:|---:|
| Correct status | 95.08% | 96.43% | 100.00% |
| Stale or absent | 2.33% | 2.15% | 0.00% |
| Missed due identification | 9.69% | 3.50% | 0.07% |
| Due but uninspected | 39.55% | 39.26% | 37.46% |
| Full reconciliation | 94.50% | 95.94% | 99.68% |
| Accurate source journal coverage | 90.92% | 93.21% | 100.00% |
| Missing field detection | 93.33% | 97.95% | 100.00% |
| Restricted delay in simulated hours | 3.41 | 2.77 | 0.00 |
| Administrative task units | 816.8 | 587.5 | 124.9 |
| Visible due queue left open | 29.97 | 35.73 | 36.53 |
| Mean local computation in ms | 0.572 | 0.505 | 34.862 |

The manual simulations performed inexpensive in-memory operations. Central incurred actual HTTP and transactional database work. The runtime gap cannot estimate human effort. Administrative tasks have unequal duration and exclude infrastructure maintenance. Perfect source status does not prevent missing staff edits. Same-hour posting is a design input. Central can show a larger queue because it identifies more true work.

The primary paired status advantage over Enhanced was 3.57 percentage points (approximate 95% interval 3.01 to 4.13). The missed share fell by 3.43 points (2.62 to 4.24). The difference narrowed to 1.80 points for due cases left uninspected. See [statistical details](STATISTICAL_ANALYSIS.md) and [all conditions](WORKFLOW_COMPARISON.md).

![Run distribution, quality workload and sensitivity](screenshots/study-sensitivity.png)

## Where performance fell short

- At low errors Enhanced reached 99.32% status accuracy. Reference worklists were equally accurate. Under an integration-only outage the current central status rate dropped to 75%, including under perfect manual processing. The recovery poll applied the changes after scoring, with an idle repeat. Real outages could affect access to the manual source too.
- Limited capacity left 84.42% of true due work uninspected centrally. In the high-volume scenario 68.99% remained uninspected. No successful outreach or queue resolution was simulated.
- The [weighted matching experiment](DUPLICATE_DETECTION.md) improved mean F1 over exact but introduced 687 extra false positives across 30 held-out runs. Its small F1 advantage over a seven-day window was uncertain. No operational rule changed.

## Validation

The complete local command was `.venv/bin/python -u verify_milestone_5.py`. The recorded full run used macOS arm64, Python 3.14.6, SQLite 3.53.2 and PostgreSQL 16.2. The following checks passed.

- 30 Python tests including four new comparison tests. Original 50,000-row reproducibility, SQLite and PostgreSQL integration, failed-page recovery, staff preservation, UI smoke and Chrome regression checks passed. Both dbt builds passed 62 tests each.
- New checks cover input immutability, deterministic generation, source version and deadline controls, withheld future events, unknown IDs, zero denominators, six- and seven-day boundaries, unchanged exact matching, real stale saves, outage and checkpoint write rollback.
- The verifier reconciled clinic counts, CSV round trips, paired summaries, pair counts, F1 and a regenerated comparison table. A separate repeat produced identical non-timing values in 1,080 run rows, 4,320 clinic rows, 200 matching rows and 903 non-timing summary rows. All 120 inbox and answer files matched byte for byte. Timings vary.
- The Excel example reopened with 240 rows and 92 due. All computed due, missing and candidate flags matched independent checks. The first preview showed raw time serials. An explicit UTC timestamp format corrected the display. Native Microsoft Excel was unavailable. The [workbook notes](SPREADSHEET_BASELINE.md) describe the checks and limits.
- For the original benchmark, both reference exports matched and subsequent sync produced 50,001 current rows separately. Existing seed 42 outputs, the application and its duplicate rule are unchanged.

## Interview preparation and release

Explain how pairing holds workload constant and why repeated source messages must not become new cases. Show the difference between a missed alert and an uninspected alert using the capacity chart. Demonstrate how an outage reverses the status comparison. Describe the independent test split, the false-positive cost and why the exact rule remains in place. Explain which components actually ran and which staff decisions were simulated.

For a future portfolio review, include the reproducible command, environment requirements, synthetic-data statement, example workbook, matched results and failure case. Keep external publication a separate decision. See [business recommendations](BUSINESS_RECOMMENDATIONS.md). No Milestone 6 implementation has begun.
