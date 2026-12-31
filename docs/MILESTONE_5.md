# Milestone 5 · Controlled workflow evaluation

Jun Lee supplied the four-clinic problem, operational priorities and acceptance criteria. The assistant designed the hypothetical workload, implemented the experiments and prepared the evidence. This independent AI-assisted simulation makes no historical employer, clinical or financial claims.

[Protocol](EXPERIMENTAL_DESIGN.md) · [Measured report](MILESTONE_5_REPORT.md) · [Tracker](SPREADSHEET_BASELINE.md) · [All conditions](WORKFLOW_COMPARISON.md) · [Statistics](STATISTICAL_ANALYSIS.md) · [Pair study](DUPLICATE_DETECTION.md) · [Recommendations](BUSINESS_RECOMMENDATIONS.md)

## Reproduction

From referral-desk, use the [Milestone 4 setup](MILESTONE_4.md) and the [plotting environment](../START_HERE.md#full-verification). In the activated application environment run

```bash
python -u verify_milestone_5.py --pg-bin "$(pg_config --bindir)" --plot-python .venv/plots/bin/python
```

This includes the complete previous verification. For a faster repeat after it passes, append `--study-only`. The comparison itself runs locally against SQLite and the simulated loopback HTTP API. The previous suite exercises both SQLite and temporary PostgreSQL. No configured database or remote service is required. Verification requires Python assertions enabled.

Use `--pg-bin` for alternative PostgreSQL binaries. Plotting defaults to the current Python interpreter. Set `--plot-python` to an interpreter with numpy, pandas and matplotlib. The optional example workbook requires a separately available Node runtime with @oai/artifact-tool. Enable `--node-root` with its directory containing bin/node and node_modules. This is a portability dependency of the workbook step. Excel is not required for automated checks.

The script creates a fresh generated/study-… folder and, with the optional toolchain, a matching outputs/study-…/Tracker.xlsx. Use only a completed PASS run. All raw files and workbooks stay outside Git. Existing study folders are never overwritten. Operational outcomes are deterministic on the recorded environment. Runtime measurements, workbook metadata, random audit IDs and rendering metadata can vary.

## How to read the experiment

A paired comparison gives three trackers the same inbox. An independent answer file records the expected versions, intended staff deadlines and duplicate families. The evaluator compares each tracker with that file after the observation window closes. An alert means a case appeared on a list. A second question asks whether staff had enough inspection slots to see it. Neither means someone contacted a patient.

The generated inbox includes old deliveries and replays, with a separate held-back future version in the answer file. Source state, staff assignments and pair labels are produced before scoring. The inbox uses the same immutable rows in all arms. The input hash checks for changes, and the same condition and seed drive the staff schedule. Staff edits are authorized at hour 24. A delayed or omitted request still counts toward the target state. Current queues are scored at hour 32. Outage recovery happens on an isolated database after copying the measured state. Recovered data cannot alter that snapshot. Staff logs use wall-clock timestamps for ordering while reported delays use the scenario clock.

### What actually runs

- Basic and Enhanced are Python models of human transfer, review and reconciliation with Excel-compatible snapshots. The Excel example implements the enhanced sheet's interactive controls. Human error rates and processing times are assumptions.
- Central uses real FastAPI, EHR mapping, standardized status validation, SQLite constraints, versioned updates, checkpointing, journal, worklist and workflow saves. It submits a second write from the same stale snapshot for contested edits. This is a controlled interleaving, not a simultaneous load test. One flagged case per available batch receives a real Under review save. Remaining inspections are capacity accounting. No UI click times are inferred.
- In the outage tests the change feed exists, but the client fetch raises a temporary failure twice, including one retry. The manual source remains accessible. The database serves its old checkpoint until the after-close catch-up. This isolates an integration outage. It does not represent every type of EHR outage.

## Metric contract

All counts below are per synthetic run through close. N includes every issued referral, even those absent from a tracker. D includes all currently pending gold records due on or before the check date, including missing IDs. Use the authorized staff date when supplied or creation plus seven calendar days otherwise. No denominator means a count. Blank ratios have no eligible denominator.

| Field | Formula, denominator and exclusions |
|---|---|
| status_rate | Correct current status / N. A missing row is incorrect. |
| stale_rate | Missing rows or rows with the wrong source stamp / N. A typo at the current stamp can be incorrect without being stale. |
| reconciliation | Exact match of all nine source fields and intended next contact / N. |
| miss_rate | Gold due cases absent from identified queue / D. Extra alerts counted separately in false_alerts. |
| uninspected_rate | Gold due cases outside first capacity slots / D, including misses. Extra alerts can consume slots. |
| missing_recall | Detected gold missing ID, missing code and incomplete-document instances / all such field instances. Multiple issues can occur on one referral. Nonblank ODD tokens counted separately. |
| precision and recall | True flagged unordered pairs / flagged pairs and true flagged pairs / all repeat pairs respectively. Missing identifiers stay in recall denominator. |
| conflict_rate | Unsafe second writes / assigned competing opportunities, including ones never reached. blocked counts attempted competing writes safely stopped. |
| audit | Accurately logged distinct source versions / issued distinct versions. Replay of a version can fill an earlier journal gap. This excludes staff notes and does not measure every delivery. |
| delay | Sum of restricted hours from release to the start of the final correct source state / N. Unavailable or incorrect at close uses close minus release. A valid manual replay may restore a row. Staff deadlines excluded. Automated zero means same simulated hour. |
| actions | One per spreadsheet delivery opportunity, sampled comparison, repair, basic row scan, attempted staff edit, consumed inspection slot or outage intervention. Basic scans bundle all checks. Central has no manual transfer or scan cost. An invalid enhanced entry corrected by validation counts as one repair. Omitted staff requests are assigned but unattempted. |
| interventions | Validation corrections, reconciliation repairs, blocked second edits and outage recovery interventions. Blocked writes already count as attempts in actions. Do not add these columns. |
| quality_open, followup_open | Distinct visible flagged rows or alerts beyond respective inspection budgets. Quality flags combine missing and duplicate issues. Hidden misses excluded. These queues measure outstanding inspections, not resolutions. |
| runtime_ms | Wall time around the workflow function, excluding generation, scoring, plots and server startup. Includes fresh database initialization, HTTP processing, actual saves and recovery where applicable. These are unequal computational workloads. |

## Tableau input map

Use Text File with UTF-8 comma delimiters, first row as headers. Treat each file as a separate source. Do not join duplicate samples to workflow seeds or multiply run rows by clinic detail.

| File | Unique grain | Suggested view |
|---|---|---|
| runs.csv | scenario, seed, workflow | Filter condition, compare AVG(status_rate), AVG(miss_rate) and AVG(uninspected_rate) as percentages. Put seed on Detail for distributions. Keep input_sha256 as text. |
| clinics.csv | scenario, seed, workflow, clinic | Compare AVG([missed]/[due]) for nonzero due cells. SUM(missed)/SUM(due) instead weights larger batches. |
| summary.csv | scenario, metric, workflow, contrast | Filter one metric and contrast. Plot mean with lower and upper. For differences workflow denotes the comparator. Relative is a fraction. |
| pairs.csv | split, seed, rule | Select test only. Compare AVG(precision), AVG(recall), AVG(f1), SUM(fp), SUM(fn) and AVG(reviews). |
| Basic.csv, Enhanced.csv | ref within each file | Inspect sample moderate tracker rows. Never aggregate both as one population. |

The plots are exported as PNG and SVG. Inputs live in inputs/seed-size folders. Timing-free comparison tables regenerate from the CSVs and must match the published Markdown. The report checker also recomputes paired contrasts, intervals, primary ratios, clinic controls, F1 and input hash consistency. See study/ for code and test_study.py for boundary and failure fixtures.
