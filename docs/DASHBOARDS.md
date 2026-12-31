# ReferralDesk analytics

[Portfolio](../README.md) · [Verification report](MILESTONE_6B_REPORT.md) · [KPI definitions](KPI_DICTIONARY.md) · [Field dictionary](tableau/DATA_DICTIONARY.md)

For the [public edition](PUBLIC_DEMO.md) launch `public_app.py` with the bundled data. The screenshots and setup below document the extended local workspace.

These are working Streamlit and Plotly views of synthetic data. Use **Analytics** in the existing application sidebar. Expand the upper-left control on a phone. The original **Overview** and staff worklist use their own database, clinic scope and check date.

## Run locally

From the repository root, use the [application environment](../README.md#run-locally) with the packages in requirements-local.txt. Plotly 6.7.0 is required. With dependencies available locally, no external service or Tableau installation is required.

```bash
unset DATABASE_URL TEST_POSTGRES
python prepare_dashboards.py
python -m streamlit run app.py --server.address 127.0.0.1
```

Open the loopback address printed by Streamlit. Stop with Ctrl+C. Preparation is a one-time step per checkout. It runs the seed 42 generator, a temporary SQLite import, and the controlled simulation using a temporary local HTTP server. The source experiments print their progress by seed. The dashboard CSVs are already prepared on the development machine. Rerunning preparation replaces just the three dedicated synthetic output files after validating all three. No staff database or historical run is required. For the isolated large worklist run `python scale_demo.py` after preparation.

If completed dbt and experiment exports already exist, use this alternative command with the actual run directory names from the [full verifier](../START_HERE.md#full-verification).

```bash
python prepare_dashboards.py --bi generated/BI_RUN --study generated/STUDY_RUN
```

The dbt route selects the baseline, reconciles five summary tables and validates the paired scenarios. Both paths must reproduce the same three approved file hashes. Missing or changed inputs display a recovery instruction. A deliberate benchmark change requires a new review of the definitions, acceptance tables and hashes.

## Executive Overview

![Executive Overview showing status, age and clinic-level workload](screenshots/dashboards/executive-desktop.png)

Choose any combination of clinics and specialties. Leaving either list empty includes all values. Both creation dates are inclusive. **Reset filters** restores the whole benchmark. A partial date range or an empty result clears the previous cards, charts and download. The check date stays at October 11, 2026.

The insight combines overdue referrals and referrals due on the check date. They are disjoint. The quality card counts each flagged referral once, including records with multiple issues. Both distribution charts include closed cases. Hover for the count and denominator. **Download CSV** exports every referral in the current selection, one row per referral.

## Clinic Operations

![Clinic Operations comparing rates, age, documentation and missing information](screenshots/dashboards/operations-desktop.png)

Select a bar in **Age of pending referrals** to focus on that clinic or use the clinic dropdown as a keyboard alternative. Switch back to Executive Overview to see the same cohort. Reset from either dashboard. After changing clinics, filter dates and specialty to compare similar cohorts.

- Pending rate uses all selected referrals. Overdue share uses only pending cases. Amber ▲ means the clinic exceeds total overdue divided by total pending for the filtered cohort. It is a comparison cue, never a clinical threshold.
- Age means calendar days since creation. The age chart omits clinics with no pending work. A dash denotes an unavailable rate. Documentation completeness includes all statuses.
- Pending missing ID and missing documents can overlap. Duplicate counts are flagged rows, including both members of a candidate pair. Neither implies a confirmed duplicate.
- The generator assigns clinics different age ranges and document probabilities. A high overdue rate is a reason to investigate workload composition. It cannot establish poor staff performance.

## Workflow Evaluation

![Workflow Evaluation with paired estimates, integration outage, inspection limits and matching trade-offs](screenshots/dashboards/evaluation-desktop.png)

Choose one of twelve scenarios. The comparison, takeaway, intervals and top download update together. Reset returns to Moderate. The outage and staff comparisons stay fixed so a favorable selection cannot hide a failure mode. Each chart has its own labeled scale. The table includes Basic Excel and Enhanced Excel simulations implemented in Python.

A run's status accuracy is correct statuses divided by batch size. Reconciliation uses fully matched records divided by batch size. Missed identification and uninspected work each use all truly due cases. Missed referrals are included in uninspected work. Adding those two percentages double-counts cases. Rates are averaged over 30 matched seeds. The cards use the mean of within-seed differences, ReferralDesk minus Enhanced Excel, in percentage points. The approximate 95% margin is 2.04523 times the sample standard deviation of those differences divided by the square root of 30. A negative missed identification difference favors ReferralDesk. See the [protocol](EXPERIMENTAL_DESIGN.md) and [uncertainty analysis](STATISTICAL_ANALYSIS.md).

Expand **Compare matching rules** to inspect and download the separate held-out pair study. W0 is exact matching, W1, W3 and W7 allow date differences in days, and S6 is weighted matching at a development-selected threshold. The download contains seed, rule, true positives, false positives, false negatives, reviews and unreachable pairs. Each row represents one rule in one test seed. Rates are run means. Counts are totals, except reviews per run. See [matching definitions](DUPLICATE_DETECTION.md).

## Why these inputs stay separate

| Generated file | Row meaning | Filters |
|---|---|---|
| ReferralSnapshot.csv | One of 50,000 current referrals | Clinic, specialty and creation dates |
| WorkflowRuns.csv | One workflow in one scenario and seed, 1,080 rows | Scenario only, 90 rows per export |
| PairTrials.csv | One rule in one held-out batch, 150 rows | Fixed separate comparison |

The app never joins these sources. The first two files follow the [Phase 1 field contract](tableau/DATA_DICTIONARY.md). Actual worklist changes, sample imports and notes cannot affect the benchmark. The CSVs live under ignored generated/dashboards. The [Tableau planning kit](tableau/README.md) and [offline HTML prototype](TABLEAU_GUIDE.md#html-prototype-gallery) remain supplementary.

## Reproduce the checks

```bash
python -m unittest discover -v
python verify_dashboards.py --browser
```

Omit --browser to run independent numerical checks and Streamlit widget tests without Chrome. With local Chrome and requirements-browser.txt installed, use `python verify_dashboards.py --screenshots generated/review-shots` to capture nine images in a separate directory. Desktop images use twice the CSS pixel density. The browser test uses a disposable copy and a loopback server. See the [implementation report](MILESTONE_6B_REPORT.md) for scope and measured results.
