# ReferralDesk
**Multi-Clinic Referral Management & Healthcare Analytics Platform**

## Tableau planning kit · Milestone 6B Phase 1

Synthetic records only. These are static design mockups based on validated exports. Tableau Desktop was unavailable. No native workbook has been built or tested. References to Excel describe Python workflow simulations. The previous four-view HTML gallery remains a separate working prototype.

[Step-by-step build](BUILD.md) · [Data dictionary](DATA_DICTIONARY.md) · [Exact calculated fields](CALCULATIONS.md) · [Expected KPI values](CHECKS.md)

### 1. Executive Overview

**Decision** How much work requires attention across clinics? Start with pending volume and separate overdue work from work due today. Quality flags count distinct referrals. The distributions include all statuses. The check date is fixed.

![Executive dashboard design with 50,000 current referrals, 22,624 pending and 16,913 overdue](executive.png)

### 2. Clinic Operations

**Decision** Where could the coordinator investigate first? Clinic A has the most overdue records while D has the highest overdue share. Use the same cohort before comparing rates. The date windows and documentation probabilities differ by design. A lower rate alone cannot establish better staff performance.

![Clinic design comparing volume, rates, age, documentation and barriers to contact](operations.png)

### 3. Workflow Evaluation

**Decision** What happens if synchronization fails or staff cannot inspect the whole queue? The table and paired intervals respond to a scenario parameter. The two risk panels always compare Moderate with Outage and Limited, respectively. The error-free tie and the outage reversal are essential controls.

![Study design with three simulated workflows, fixed failure and capacity comparisons, and paired confidence intervals](evaluation.png)

## Design system

- **Canvas.** Fixed 1440 × 960 desktop layout. Use a navy 68 px navigation band, 40 px side margins, 20 px between white panels, 18–24 px inner padding and a 112 px title and filter area. Use tiled containers, a light #F1F5F8 background and #D7E2EA borders. Keep “Synthetic data” visible on every view. Previews show the intended reading order. Tableau cards can have square corners.
- **Type.** Arial or Tableau Book with Tableau Semibold for emphasis. Start at 24 pt page titles, 26 pt key values, 15 pt panels, 12 pt rows and 11 pt controls. Use sentence case. Align numeric cells to the right. Use commas for counts, two decimals for percentages, one for mean age and signed percentage points for paired differences.
- **Color.** Navy #102F49 for structure and baseline, teal #006E68 for primary comparisons, #466076 for secondary labels, amber #995000 for attention and red #AC352B for overdue or disrupted service. On white, calculated text contrast ratios are 13.77, 6.12, 6.57, 6.00 and 6.37 to one respectively. Retain readable labels, exact values and fixed category order so color is never the sole cue. These are palette checks, not a native accessibility audit.
- **Charts.** Use zero-based bars for ordered counts, grouped bars for paired conditions and text tables for exact workload comparisons. Keep a shared scale within each panel. Use a visible warning label when an integration is offline. No trend lines, completion-time estimates or combined totals across different scenarios.
- **Interactions.** Snapshot filters are clinic, specialty and inclusive creation dates. Study selection affects only the upper table and intervals. Show denominator, scope and definition in tooltips. Suppress unsupported values. Keep the fixed risk comparisons visible for every scenario.

## Data preparation and provenance

The review kit contains ReferralSnapshot.csv and WorkflowRuns.csv plus validation.txt. In the repository these are generated locally and excluded from Git. The first file holds 50,000 current cases. The second holds 1,080 run observations across 12 scenarios, including two exploratory variants. Never join these files. See the [relationship and metric rules](DATA_DICTIONARY.md).

Source review covered both dbt reporting cuts, the original synthetic fixtures and reference controls, the 20 dbt models, the study outputs and the prior Tableau specifications. The updated cut is a separate stress case. The baseline contact and review marts are empty. The synchronization mart describes poll activity. None of these can add a valid historical backlog or completed contact measure to the dashboard. The benchmark truth file, synthetic spreadsheet samples, pair study and clinic-level study export are not dashboard sources.

To rebuild from a configured repository, run the Milestone 5 verifier. Use its printed analytics and study run directories, replacing BI_RUN and STUDY_RUN below. If a verified pair already exists, run just the second command. The preparation script uses the Python standard library.

```bash
.venv/bin/python -u verify_milestone_5.py
python3 tableau/prepare.py --bi generated/BI_RUN --study generated/STUDY_RUN
```

Preparation reads the baseline only, checks key uniqueness, dates, status and flag logic, reconciles five dbt rollups, verifies matched workflow inputs and compares all 144 level and 48 paired mean and interval combinations with summary.csv. It writes the two files to a fresh generated/tableau-… directory, rereads every value and records SHA-256 checksums. The static review mockups illustrate the default settings and do not refresh when filters change.


## Rebuild the review package

The preparation command above also compares every clinic acceptance cell in CHECKS.md to the exported CSV, including totals and two filtered cohorts. A discrepancy stops preparation. Correct the documentation only after checking the benchmark inputs and denominators.

For the optional image and ZIP build, use a Python environment containing pandas, Playwright and Python-Markdown (pip package Markdown), with local Chrome installed. Run the following from the repository root with the new export folder in place of TABLEAU_RUN.

```bash
python3 tableau/review.py generated/TABLEAU_RUN
```

This refreshes the three PNGs in docs/tableau and creates ReferralDesk-Tableau-Phase1.zip in the supplied export folder. The builder checks source hashes, clinic labels in the offline Chrome render, panel overflow, the generated HTML acceptance tables, archive integrity and local HTML links. Open START.html after extraction. Snapshot filters and the scenario selector are design elements in the images. The build guide describes their intended behavior in Tableau.
