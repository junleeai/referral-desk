# Tableau build guide and offline gallery

The primary implementation uses [Streamlit and Plotly](DASHBOARDS.md). For optional Tableau construction, use the [Milestone 6B Phase 1 planning kit](tableau/README.md). The four-view guide below documents the earlier Milestone 4 prototype and uses different CSV headers.

Tableau was unavailable on the test Mac. These are implementation specifications for Tableau Desktop. No workbook was authored or tested. The screenshots are from the locally tested HTML prototype. Open the generated baseline/dashboard.html directly in Chrome. It embeds synthetic records and requires no server. All four views share filters and a reset button.

## Local connection

1. Run the [verifier](MILESTONE_4.md). Use only the printed run folder. Choose **Connect → Text File**, open baseline/operations.csv and name the source Referral baseline. Use UTF-8, comma separator, double-quote text qualifier and first row as field names. Keep a single logical table. See [Tableau text files](https://help.tableau.com/current/pro/desktop/en-us/examples_text.htm).
2. Keep the following original column names for formulas, renaming any auto-formatted captions back to the CSV headers. Use string dimensions for referral_id, clinic_id, clinic, specialty, status and age_band. Keep age_band discrete text even when the preview guesses numbers. Use Date for created_date, check_date, due_date, week_start and month_start. Keep source_time as text preserving the UTC offset. Set all remaining fields to Number (whole) measures with default SUM except age_days, which must be averaged or grouped. Hide clinic_id and source_time in presentation sheets. Validate 50,000 rows and 50,000 distinct referral IDs.
3. Keep executive, clinic, specialty, creation and aging CSVs as independent controls. Followups, reviews and sync files are optional separate sources. Baseline followups and reviews are header-only. Use updated/ for the nonempty workflow exercise in a separate workbook, labeled 13 Oct. Never append cuts or physically join facts to detail. Save locally only.
4. Put clinic and specialty on Filters as multiple-value dropdowns, all selected. Add created_date as a continuous inclusive range with both ends initially unrestricted. For each filter select **Apply to Worksheets → All Using This Data Source** and show each control once per dashboard. Keep status off the shared filters. Do not enable automatic filter actions on status or reason charts. See [Tableau filter scope](https://help.tableau.com/current/pro/desktop/en-us/filtering_global.htm).
5. Create an integer parameter **Age threshold**, list 14, 30 and 45, default 30. Show the control on operations and clinic dashboards and insert its value into the older-pending column title. This optional Tableau extension changes only the older-pending count. The prototype fixes it at 30. See [Tableau parameters](https://help.tableau.com/current/pro/desktop/en-us/parameters_create.htm). Keep check_date fixed throughout.

## Calculated fields

Create one field per row. Use the captions at left. Unavailable ratios return null. Format special values as a dash.

| Caption | Tableau expression |
|---|---|
| Referrals | `COUNT([referral_id])` |
| Completion rate | `IF [Referrals]>0 THEN SUM([completed])/[Referrals] END` |
| Pending rate | `IF [Referrals]>0 THEN SUM([pending])/[Referrals] END` |
| Overdue rate | `IF SUM([pending])>0 THEN SUM([overdue])/SUM([pending]) END` |
| Due inclusive | `SUM([overdue])+SUM([today])` |
| Due share | `IF SUM([pending])>0 THEN [Due inclusive]/SUM([pending]) END` |
| Mean pending age | `AVG(IF [pending]=1 THEN [age_days] END)` |
| Older pending | `SUM(IF [pending]=1 AND [age_days]>=[Age threshold] THEN 1 ELSE 0 END)` |
| Flag rate | `IF [Referrals]>0 THEN SUM([flagged])/[Referrals] END` |
| Missing documents rate | `IF [Referrals]>0 THEN SUM([documents])/[Referrals] END` |
| Missing code rate | `IF [Referrals]>0 THEN SUM([missing_code])/[Referrals] END` |
| Missing ID rate | `IF [Referrals]>0 THEN SUM([missing_id])/[Referrals] END` |
| Candidate rate | `IF [Referrals]>0 THEN SUM([duplicates])/[Referrals] END` |
| Review resolution, reviews source | `IF SUM([reviewed_versions])>0 THEN SUM([resolved])/SUM([reviewed_versions]) END` |
| Rejection share, sync source | `IF SUM([deliveries])>0 THEN SUM([rejected])/SUM([deliveries]) END` |

## Worksheet recipes

For each card, use a Text mark with no shelves. Insert the large measure on the first line and its context measure below. Sum raw numeric fields exactly once. Use Referrals for record counts. For percentage cards include numerator and denominator in Tooltip. Give each worksheet a unique name prefixed by dashboard letter.

| Sheet | Rows | Columns | Marks and sorting |
|---|---|---|---|
| Status mix | status | Referrals | Horizontal bars in Pending, Scheduled, Completed, Cancelled order |
| Overdue share | clinic | Overdue rate | Bars A–D, fixed 0–1, label percent, tooltip SUM(overdue) of SUM(pending) |
| Intake | Referrals | week_start exact discrete date | Vertical bars ascending, label counts, show Monday date and partial-week caution |
| Aging | age_band | SUM(pending) | Bars in 0–6, 7–13, 14–29, 30+ order |
| Destination | specialty | SUM(pending) | Bars alphabetically, include Overdue rate in tooltip |
| Flag reasons | Measure Names | Measure Values | Bars restricted to SUM of documents, missing_code, missing_id and duplicates. Label each as missing or candidate. Warn that reasons overlap. |
| Flag share | clinic | Flag rate | A–D, 0–1, tooltip SUM(flagged) of Referrals |
| Overdue volume | clinic | SUM(overdue) | A–D, include SUM(pending) |
| Work queues | specialty or clinic | Measure Names | Text using Measure Values restricted to Referrals, pending, overdue, today, Overdue rate, Older pending, Flag rate |
| Quality table | clinic | Measure Names | Text using Referrals, documents, missing_code, missing_id, duplicates, flagged and Flag rate |

For count tooltips show dimension, count, cohort and check day. Use a short definition from the [dictionary](KPI_DICTIONARY.md). Label today separately. Never sum overlapping reason counts to obtain total flagged. Keep filters consistent when duplicating worksheets.

## Layout and acceptance

Use a tiled 1360 × 960 canvas, 32 px side padding, 16 px gutters, navy header with **Synthetic data · 11 Oct 2026**, four navigation buttons, title and filters, four equal cards, two equal charts and a full-width bottom panel. Allocate 200 px for header and controls, 140 for cards, 260 for charts and 260 for the bottom panel, leaving space for gutters and the definition footer. Use a pale #F1F5F8 background, white panels, #142F46 text, #08776F and #3467A0 bars, visible labels and no color-only encoding. Use 28 pt KPI numbers, 16 pt panel titles and 11 pt body text. Display integer thousands separators, two decimal percentages and one decimal age. Start count axes at zero. Add navigation actions to each named dashboard.

| Dashboard | Cards from left | Charts from left | Bottom |
|---|---|---|---|
| A Executive overview | Referrals, pending with Pending rate, Completion rate with completed, overdue with Overdue rate | Status mix, Overdue share | Intake |
| B Referral operations | pending, overdue, today, Mean pending age | Aging, Destination | Work queues by specialty |
| C Data quality | Referrals, flagged with Flag rate, documents with missing rate, duplicates | Flag reasons, Flag share | Quality table |
| D Clinic performance | Referrals, pending, overdue, flagged | Overdue volume, Overdue share | Work queues by clinic |

Before accepting a future workbook, compare A with 50,000 / 22,624 / 24.94% / 16,913. B should show 706 due today and 4,787 pending at least 30 days old. C should show 9,292 flagged. Select Clinic D on D and verify 7,005 / 3,127 / 2,703 / 1,959. Check the other dashboards inherit that filter. Clear it, compare a single creation day against creation.csv, then reset. Test an empty selection and restore the original dates.

## HTML prototype gallery

![Executive overview](screenshots/bi-executive.png)
![Referral operations](screenshots/bi-operations.png)
![Data quality](screenshots/bi-quality.png)
![Clinic performance](screenshots/bi-clinics.png)
