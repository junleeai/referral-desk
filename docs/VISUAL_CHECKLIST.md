# Milestone 6B visual asset checklist

Phase 2 now includes [full-resolution Streamlit screenshots](MILESTONE_6B_REPORT.md#screenshot-gallery) of all three dashboards. The original 6A inventory follows. All linked images already exist. No new demo capture, video, Tableau workbook or public release is part of 6A. The recommended sequence starts with the operational decision, shows the evidence, then explains the engineering.

## Priority 1 · Main portfolio story

| Review | Existing asset | What the viewer should see | Caption and verification |
|---|---|---|---|
| [ ] | [Operational overview](screenshots/overview.png) | A coordinator can see the size and age of the queue. Keep the synthetic label, check date and clinic scope visible. | Seed 42 snapshot. 16,913 overdue plus 706 due today equals 17,619 due. [Control totals](MILESTONE_3_REPORT.md) |
| [ ] | [Comparison chart](screenshots/study-comparison.png) | Keep both the moderate and outage rows legible with the workflow legend. Distinguish missing from uninspected work. | Standard batches of 240, volume batches of 480. The outage reverses the comparison. [Study table](WORKFLOW_COMPARISON.md) |
| [ ] | [Clinic performance](screenshots/bi-clinics.png) | Pair counts with denominators. Clinic A has the most overdue referrals, D the largest overdue share. | Label as an offline HTML prototype. The ranking changes under a shared age window. [Sensitivity check](BUSINESS_INSIGHTS.md) |
| [ ] | [System architecture](diagrams/system.svg) | Trace a synthetic update through the operational store into reporting. | Use the scalable original. Label the local mock and PostgreSQL reporting path. [Architecture](ARCHITECTURE.md) |

## Priority 2 · Technical evidence

| Review | Existing asset or proposed capture | Decision it supports |
|---|---|---|
| [ ] | [Follow-ups](screenshots/followups.png) and [details](screenshots/details.png) | Show why a case is due. A future paired capture could show one staff note surviving a source correction. Do not combine different referral IDs as a before-and-after example. |
| [ ] | [Sync monitor](screenshots/sync.png) and [rejected events](screenshots/investigations.png) | Trace an invalid delivery to its review reason. These screens show the large demo with three added rejects, not the experimental outage. [Demo scope](APPLICATION_GUIDE.md) |
| [ ] | [Data quality](screenshots/bi-quality.png) and [matching chart](screenshots/study-matching.png) | Show overlapping flags separately from unordered pairs. Use different panels for the original benchmark and held-out matching study. [Pair definitions](DUPLICATE_DETECTION.md) |
| [ ] | [Reporting flow](diagrams/analytics.svg) and [operational schema](diagrams/database.svg) | Explain why two actions on one referral do not double the referral count. Consider a future capture of generated dbt lineage beside the tested model. |

## Priority 3 · Supporting views

- [ ] [Executive overview](screenshots/bi-executive.png) and [operations](screenshots/bi-operations.png) for BI interviews. Label creation cohorts and current status. Avoid claims about historical backlog.
- [ ] [Run distribution and sensitivity](screenshots/study-sensitivity.png) for analytical interviews. Explain the inspection budget and exploratory assumptions.
- [ ] [Workflow comparison](diagrams/workflow.svg), [synchronization](diagrams/sync.svg) and a future view of the [enhanced tracker](SPREADSHEET_BASELINE.md) for workflow reviews. Use only a synthetic workbook from a completed verifier run.

## Acceptance checks for future use

- [ ] Preserve synthetic labels, denominators, axes, scenario, date and source links. Pair every positive comparison with the relevant limitation.
- [ ] Check legibility at desktop and mobile widths, provide alt text and keep a full-resolution version available. Prefer SVG for diagrams and regenerated plots.
- [ ] Keep local paths, private browser tabs and credentials out of captures. Use no employer screenshots, patient records or branding.
- [ ] Verify figures against the matching report before release. Distinguish inspection from successful contact, simulated task units from time savings and HTML from native Tableau.
