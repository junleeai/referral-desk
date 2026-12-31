# Milestone 4 · Measured results

**Passed locally.** Independent synthetic simulation on macOS 27.2 arm64, Python 3.14.6, SQLite 3.53.2, PostgreSQL 16.2, Chrome 159.0.8154.113 and a separate Python 3.11.14 environment with dbt Core 1.11.17 and dbt-postgres 1.10.2. Run with `.venv/bin/python -u verify_milestone_4.py` after [setup](MILESTONE_4.md). Measurements are one local verification run. Timings will vary.

## Reconciliation

| Measure | Initial, 11 Oct 2026 | Updated workload, 13 Oct 2026 |
|---|---:|---:|
| Current referrals | 50,000 | 50,001 |
| Pending | 22,624 | 22,125 |
| Scheduled | 12,402 | 12,702 |
| Completed | 12,468 | 12,568 |
| Cancelled | 2,506 | 2,606 |
| Overdue | 16,913 | 17,962 |
| Due today | 706 | 701 |
| Flagged union | 9,292 | 9,291 |
| Missing documents | 5,479 | 5,478 |
| Missing code | 2,521 | 2,521 |
| Missing patient ID | 686 | 686 |
| Duplicate rows | 1,174 | 1,174 |
| Logged contacts | 0 | 2 |
| Deliveries to date | 50,000 | 50,609 |

The baseline matched SQLite's CSV control and the operational PostgreSQL overview including clinic breakdowns. The four age groups held 11,054, 11,051, 17,262 and 10,633 referrals. Overdue plus today equals the [original](MILESTONE_1_REPORT.md) 17,619 due. Excluding today matches the [application](MILESTONE_3_REPORT.md). Pending share was 45.25%, completed share 24.94%, overdue share of pending 74.76% and inclusive due share 77.88%. The 9,292 distinct flagged rows represent 18.58% of referrals. Summing reasons would count 9,860 flags.

The second cut received 1 insertion, 601 updates, 2 unchanged, 2 stale and 3 rejected events. The next poll recorded zero deliveries. Two contacts touched one referral. Two referral decisions reduced to one reviewed version with latest state Resolved. A rejected event had one Open investigation. Baseline resolution is unavailable. The tiny scripted updated sample is a functional check only. Updated status and flag totals matched the SQLite replay. Due comparisons used PostgreSQL's operational overview because only that scenario had the additional contacts. These cuts use different check days and workloads. Differences cannot measure improvement.

## Runtime

| Measurement | Initial | Updated |
|---|---:|---:|
| dbt build, seconds | 3.827 | 3.578 |
| Nine CSV exports, seconds | 0.3189 | 0.3190 |
| Read clinic mart, median / p95 ms | 0.0356 / 0.0911 | 0.0390 / 0.0768 |
| Group detail by clinic, median / p95 ms | 7.8946 / 7.9934 | 7.8839 / 7.9913 |
| Clinic D pending by specialty, median / p95 ms | 5.9873 / 6.0256 | 5.9538 / 6.0215 |

Build includes CLI startup, transforms and tests, excluding ingestion and catalog generation. Both are full table builds with four threads. CSV time includes ordered SQL fetch and file writing, excluding reread checks. Baseline HTML assembly from CSV took 0.2189 seconds, excluding Chrome. Query timings use perf_counter around execution and fetch over a local Unix socket with one warm-up and 20 sequential samples each. p95 is the 19th ordered observation. The queries return different fields and use warm caches. No concurrency or production SLA inference is supported.

### Individual dbt model execution times

Seconds from run_results.json. Parallel model times overlap.

| Model | Initial | Updated |
|---|---:|---:|
| dim_clinic | 0.0981 | 0.1091 |
| dim_date | 0.0629 | 0.0506 |
| dim_referral_status | 0.0929 | 0.1023 |
| dim_specialty | 0.0591 | 0.0508 |
| fact_followups | 0.0971 | 0.0994 |
| fact_quality_reviews | 0.0932 | 0.0980 |
| fact_referrals | 0.1035 | 0.0940 |
| fact_synchronization_events | 0.1930 | 0.1731 |
| int_queue | 0.1910 | 0.1711 |
| mart_aging | 0.0735 | 0.0866 |
| mart_clinic | 0.0703 | 0.0815 |
| mart_creation | 0.0720 | 0.0870 |
| mart_executive | 0.0542 | 0.0705 |
| mart_followups | 0.0318 | 0.0504 |
| mart_operations | 0.1283 | 0.1232 |
| mart_reviews | 0.0406 | 0.0372 |
| mart_specialty | 0.0605 | 0.0911 |
| mart_sync | 0.0467 | 0.0631 |
| stg_events | 0.0752 | 0.0809 |
| stg_referrals | 0.0731 | 0.0847 |

## Verification evidence and limits

- The complete chain ran 26 Python tests successfully, the seven-file reproducibility check, both original reference snapshots, UI smoke checks, failure recovery, full and incremental sync, database workflows on both engines and the Milestone 3 browser exercise.
- Both builds materialized 20 models and passed 62 dbt tests each. Keys, required values, relationships, outcomes, status, date rules, queue arithmetic, review revisions, run counters, source counts and grouped totals were checked. Missing identifiers and codes are reporting inputs. The tests retain these intentional errors. On each cut a separate negative control flipped REF000001's union flag inside a transaction. The compiled rule returned only that ID and returned no rows after rollback.
- All nine CSVs per cut were read back with explicit headers and compared field by field against query results. The browser check validated all 16 baseline KPI cards, Clinic D totals, specialty and single-day filtering, empty selection, reset and mobile page width. The static dbt catalog opened offline. The [screenshots](TABLEAU_GUIDE.md#html-prototype-gallery) show HTML output.
- Tableau Desktop was unavailable. Native workbook calculations, layout and refresh remain untested. The prototype is a frozen baseline. Query tests do not establish accessibility compliance, production-scale behavior or real clinical validity. No CI, external deployment or financial analysis was performed.

See [business findings](BUSINESS_INSIGHTS.md) for the age-window sensitivity check and [KPI contracts](KPI_DICTIONARY.md) for denominators and exclusions.
