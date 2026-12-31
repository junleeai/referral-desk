# Milestone 6B Phase 2 · Interactive healthcare analytics

[Dashboard guide](DASHBOARDS.md) · [Local setup](../README.md#run-locally) · [KPI contracts](KPI_DICTIONARY.md) · [Experimental methods](EXPERIMENTAL_DESIGN.md)

## Implementation

ReferralDesk now has three analytics destinations alongside the six existing Streamlit workspace screens. The two benchmark views answer how much follow-up is pending and where the backlog sits. The study view asks when a central system can miss follow-ups. All data is synthetic. The application runs locally.

Jun Lee defined the operational problem, chose the technology change, reviewed the proposed designs and specified acceptance criteria. The AI assistant implemented the code, browser tests, data reconciliation and documentation. Professional experience inspired the questions. This independent simulation provides no evidence of deployment, financial savings or patient outcomes.

| Layer | Responsibility |
|---|---|
| [Preparation](../prepare_dashboards.py) | Rebuild synthetic files in a temporary directory, compare hashes and replace only the validated dashboard inputs. Accept verified dbt and study runs as an alternative. |
| [Metric functions](../dashboards.py) | Validate file contents, filter referrals, compute counts and rates, match simulation groups, estimate paired intervals and compare duplicate rules. |
| [Streamlit integration](../app.py) | Route analytics before opening a staff database. Preserve workspace and dashboard widget selections independently. |
| [Charts and controls](../dashboard_ui.py) | Render cards, dynamic findings, Plotly hover labels, selectable clinic bars, responsive comparisons, resets and separate CSV downloads. |
| [Presentation](../dashboard.css) | Use navy and teal, numeric labels, visible warning markers and narrow-screen tables that stack into labeled records. |

The approved fixed snapshot makes numbers reproducible across demonstrations. It also means analytics cannot reflect new worklist edits. A separate local CSV represents each analysis unit. Charts consume aggregates so a browser does not need to draw 50,000 points. Validated inputs are cached with a file version key. All filters run before operational metrics are calculated. Downloads contain individual matching records or simulation observations.

## Screenshot gallery

These images were captured from the running Streamlit application in local Chrome. Each screenshot shows the default state. The earlier Tableau mockups remain available in the [Phase 1 design kit](tableau/README.md).

| Dashboard | Desktop | Tablet | Mobile |
|---|---|---|---|
| Executive Overview | [3000 × 2202](screenshots/dashboards/executive-desktop.png) | [834 × 2793](screenshots/dashboards/executive-tablet.png) | [390 × 2895](screenshots/dashboards/executive-mobile.png) |
| Clinic Operations | [3000 × 2902](screenshots/dashboards/operations-desktop.png) | [834 × 4004](screenshots/dashboards/operations-tablet.png) | [390 × 4154](screenshots/dashboards/operations-mobile.png) |
| Workflow Evaluation | [3000 × 2808](screenshots/dashboards/evaluation-desktop.png) | [834 × 2619](screenshots/dashboards/evaluation-tablet.png) | [390 × 2907](screenshots/dashboards/evaluation-mobile.png) |

Desktop captures use two image pixels per CSS pixel. Verification first uses the actual viewport height and then expands it to capture the full page. On narrow screens the comparison tables require more vertical scrolling. The clinic dropdown provides an alternative to selecting a Plotly bar.

## What the dashboards show

**Executive Overview.** On October 11, 2026 the snapshot contains 50,000 referrals. Of 22,624 pending cases, 16,913 were overdue and 706 were due that day. Together they represent 17,619 cases or 77.88% of pending work. Quality flags affect 9,292 unique rows. The estimated burden is the size of a worklist under a simulated seven-day policy.

**Clinic Operations.** Clinic A has the most overdue referrals at 5,029. Clinic D has the highest overdue share at 86.44% of its pending cases. The benchmark contains 4,787 pending referrals at least 30 days old, 89.04% documentation completeness across all statuses and 1,174 potential duplicate rows. Missing patient IDs affect 125, 85, 67 and 41 pending referrals across A–D, totaling 318. The [acceptance tables](tableau/CHECKS.md) show each denominator and a zero-pending example.

**Workflow Evaluation.** Each of the 12 conditions has 30 matched seeds and three simulated workflows. There are 240 referrals per batch except Volume, which uses 480. The following percentages are means of the individual run percentages. They do not refer to the operational benchmark.

| Scenario and workflow | Status accuracy | Missed identification | Reconciliation | Due uninspected |
|---|---:|---:|---:|---:|
| Moderate · Basic Excel | 95.08% | 9.69% | 94.50% | 39.55% |
| Moderate · Enhanced Excel | 96.43% | 3.50% | 95.94% | 39.26% |
| Moderate · ReferralDesk | 100.00% | 0.07% | 99.68% | 37.46% |
| Outage · ReferralDesk | 75.00% | 20.78% | 74.68% | 57.30% |
| Limited · ReferralDesk | 100.00% | 0.07% | 99.68% | 84.42% |

For Moderate, ReferralDesk minus Enhanced Excel was +3.57 percentage points for status accuracy (approximate 95% interval +3.01 to +4.13), −3.43 for missed identification (−4.24 to −2.62) and +3.74 for reconciliation (+3.16 to +4.32). With no errors in Reference, the three workflows tied on all four displayed measures. During Outage the manual source remained available and the centralized list missed more due cases than either spreadsheet. A fallback and a visible last successful synchronization time matter. A correct list still needs adequate staff capacity. See the [complete comparison](WORKFLOW_COMPARISON.md).

**Duplicate detection.** In the separate 30-seed held-out study, weighted matching found 957 additional true pairs and generated 687 additional false positives compared with exact matching. Its mean F1 advantage over a seven-day window was +0.61 percentage points with an approximate 95% interval from −0.48 to +1.70. This interval includes zero. We retained the original matching policy. [Matching evidence](DUPLICATE_DETECTION.md)

## Verification evidence

| Check | Local result |
|---|---|
| Reference snapshots, updates, replay and stale delivery | Passed |
| Unit and regression suite | 38 tests passed |
| SQLite and PostgreSQL 16.2 | Independent 50,000-row parity check passed. Full and incremental synchronization, interruption recovery, and worklist concurrency checks passed. |
| dbt | 20 models and 62 tests passed on each of the baseline and updated cuts. Only baseline enters these dashboards. |
| [Independent CSV verifier](../verify_dashboards.py) | 108 combinations of clinic, specialty and dates × 17 metrics, plus both distributions. All matched. |
| Controlled comparisons | 144 workflow means and 48 paired intervals matched direct calculations from raw run counts. All 35 held-out rule measures and the paired F1 interval matched. |
| Streamlit widget checks | Default and filtered tables, date boundaries, no pending cases, empty selection, reset, all 12 conditions, interval labels and persistent adverse comparisons passed. |
| [Local Chrome tests](../dashboard_browser.py) | All nine combinations passed at 1500 × 920, 834 × 1112 and 390 × 844. Hover, chart selection, shared filters, navigation, scenario change, reset, filtered referral and scenario downloads passed. |
| Previous application | Original UI smoke test, stale edit protection, large worklist paging, searches, filters, exports, five saved follow-ups and offline HTML dashboards passed. |

The complete Milestone 1–5 verifier passed through the controlled experiment, chart generation and tracker workbook checks. The fresh dbt and study outputs reproduced all three dashboard files byte for byte against the direct local build. The independent numerical pass on those files took 2.02 seconds on this Mac, excluding widget and browser tests. That time measures validation work only.

The independent checks read the CSVs again with Python's standard CSV reader. They use status and due dates to recompute the queue, reconstruct quality from the component flags and derive paired differences from raw counts. The verifier checks the rendered clinic and scenario table text against these validated numbers. The browser test checks horizontal overflow, clipped card and table content, Plotly text bounds, label overlap and browser errors. The screenshots also received a visual review.

The first complete browser run timed out during worklist pagination. The heading updates before the pager below the grid. The existing browser test now waits for the page number and matching button state between clicks. The isolated pagination test and subsequent full worklist run both passed. The application paging rules did not change.

## Reproduction

In the [configured environment](../START_HERE.md#full-verification), from the project root, run

```bash
unset DATABASE_URL TEST_POSTGRES
.venv/bin/python -u verify_milestone_5.py
.venv/bin/python prepare_dashboards.py
.venv/bin/python verify_dashboards.py --browser
```

With the prepared files, the final command alone verifies data, widgets and browser interactions. For database parity, use `python verify_postgres.py --bin PATH_TO_LOCAL_POSTGRES_BIN` with local server tools. For the two alternative preparation routes and screenshot commands see [the dashboard guide](DASHBOARDS.md).

## Interview explanation

**What did you build?** “My experience in healthcare referral administration inspired a question about keeping follow-up lists accurate across clinics. I specified the workflows and acceptance criteria and used AI assistance to implement and test a local synthetic prototype. The dashboards let me inspect workload, compare clinics and investigate what happens when an update fails.”

**How do the pieces work?** Python prepares three files. Streamlit collects the user's choices and reruns the view when a selection changes. pandas selects the matching rows and calculates totals. Plotly turns the results into interactive charts. Clicking an age bar changes the same clinic selection used by the dropdown. The export uses that same selection.

**How did you protect the analysis?** One referral, one workflow run and one duplicate-rule trial answer different questions. Joining them would multiply rows. A clinic rate uses the relevant cases as its denominator. A workflow comparison instead pairs runs that received identical synthetic input, takes the difference within each pair and averages the differences.

**What did you learn?** The system's advantage depended on receiving updates. During the simulated outage it performed worse than both spreadsheet workflows. Better identification alone could not eliminate uninspected work. Matching more possible duplicates increased false alarms.

## Remaining limits

The release is a single synthetic snapshot. It cannot establish historical backlog, completion time, clinical urgency or actual staff performance. Excel behavior and manual error rates are modeled. Intervals describe variation across these simulated batches only. They do not establish clinical benefit, savings or external validity. Browser coverage used Chrome viewport emulation on one Mac. Other browser engines, physical devices, keyboard-only chart operation and screen-reader behavior have not received a full accessibility audit. The prototype has no production authentication or clinical integration. No native Tableau workbook was created.
