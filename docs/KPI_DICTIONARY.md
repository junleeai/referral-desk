# KPI contracts

## Shared rules

Each row below inherits the source, grain, inclusion, null and clock rules for its section. Counts have no denominator. Rates use the indicated numerator divided by the denominator, displayed as percentages. Recalculate ratios after filtering. Pool counts before computing operational rates. The [separate experiments](DASHBOARDS.md#workflow-evaluation) give equal weight to each matched simulation run, so their estimand is the mean of run rates. An empty set has zero observations, an absent grouped row and unavailable ratios or means. Unexpected null required keys, dates and statuses fail validation. No imputation of missing patient or diagnosis data.

## Current referrals

Source is analytics.mart_operations from fact_referrals. One row per referral ID at the selected cut. Select baseline **or** updated. The Streamlit analytics views pin the baseline. Include all current statuses, flagged rows and both sides of candidate pairs. Exclude rejected deliveries, prior versions and staff revisions. Clinic, specialty and inclusive creation dates define the population before all calculations. N means row count and P means sum of pending. Binary fields contribute one for true and zero otherwise. The check date is fixed per cut. Status counts are a partition of N and do not measure throughput.

| Metric and business meaning | Numerator or count formula | Denominator | Interpretation and limitation |
|---|---|---|---|
| Total referrals | N | — | Current case volume. Patients can recur. |
| Creation volume | N grouped by created_date or Monday week_start | — | Observed intake cohorts. Partial weeks and sampling windows affect shape. |
| Pending referrals / backlog | P, status Pending | — | Open work convention excludes Scheduled. No inference about eligibility for contact. |
| Scheduled referrals | SUM(scheduled) | — | Current scheduled status. Appointment date unknown. |
| Completed referrals | SUM(completed) | — | Current completed state. Completion day unknown. |
| Cancelled referrals | SUM(cancelled) | — | Current cancelled state. Reason unavailable. |
| Completion rate | SUM(completed) | N | Current completed share including cancellations in base. No longitudinal conversion claim. |
| Pending rate | P | N | Share awaiting scheduling under demo definitions. No staffing adjustment. |
| Age in calendar days | check_date minus created_date per row | — | Age since creation, including closed records. Never time to completion. Future dates fail the scenario. |
| Pending days / mean pending age | SUM(age_days × pending) | — for total, P for mean | Total accumulated age or typical arithmetic age among pending. Long tails influence mean. |
| Age band volume | Count ages 0–6, 7–13, 14–29 or 30+ inclusive, sum pending for backlog bands | — | Older pending workload. Age does not indicate clinical urgency. |
| Overdue / overdue follow-up rate | SUM(overdue), pending due strictly before check day | — for volume, P for rate | Past-due queue. Depends on simulated follow-up policy. |
| Due today | SUM(today), pending due exactly on check day | — | Same-day workload excluded from overdue. |
| Due / due share | SUM(overdue)+SUM(today) | — for count, P for share | Reconciles inclusive Milestone 1 queue. No evidence that contact succeeded. |
| Missing documentation count / rate | SUM(documents), documents_complete is no | — or N | Indicates incomplete documentation, not which document. |
| Missing diagnosis code count / rate | SUM(missing_code), null diagnosis_code | — or N | Coding review workload. Cannot assess correctness of populated codes. |
| Missing patient identifier count / rate | SUM(missing_id), null patient_id | — or N | Potential contact blocker. Presence does not prove identity. |
| Duplicate candidate count / rate | SUM(duplicates), original worklist row flag | — or N | Rows sharing non-null patient, clinic, specialty and day. False positives and missed shifted pairs remain. |
| Any data quality issue count / rate | SUM(flagged), logical OR of the four flags | — or N | Distinct affected referrals. Resolution does not clear a source error. |
| Specialty backlog contribution | P for specialty | P across selected specialties | Share of selected backlog. Sensitive to incoming mix. |
| Referral-linked contacts | SUM(contacts) | — | All logged actions on selected current referrals, zero if none. Creation filters do not filter action dates. |

Only pending rows have a due date. Use the latest staff next_contact when present, otherwise creation plus seven calendar days. Null due on nonpending contributes zero. Missing IDs remain in P. Empty source strings for optional identifiers and codes are normalized to null by ingestion.

## Event and review populations

No referral creation filter propagates to these separate datasets. Time filters, if used, are inclusive UTC calendar days on the listed event clock. Runtime timestamps vary across reruns. Empty activity files may have only a header.

| Metric and source | Numerator or count | Denominator | Scope, interpretation and limitations |
|---|---|---|---|
| Follow-up activity, mart_followups | SUM(contacts), one per action_id | — | Group by action_date and outcome, include Unspecified legacy outcomes. Repeated attempts count separately. |
| Contacted referrals, mart_followups | COUNT DISTINCT referral_id inside each day and outcome | — | Records touched, not patients reached. Recompute from fact_followups across groups. |
| Reviewed versions / resolution rate, mart_reviews | Count versions for volume, SUM(resolved) for rate | — or SUM(reviewed_versions) | Through the build, latest revision per kind, item, stamp and duplicate flag. Resolved only. Open, Under review and Dismissed remain in denominator. Never-reviewed flags excluded. Superseded reviewed versions retained. This is decision history, not source remediation. |
| Deliveries and outcome counts, mart_sync | SUM(deliveries) or sum inserted, updated, unchanged, stale or rejected separately | — | Per poll start, one delivery per committed position. Include malformed payloads and replays even with null IDs. Empty polls contribute zero. Network failures before commit cannot be counted here. |
| Rejection share, mart_sync | SUM(rejected) | SUM(deliveries) | Share routed to investigation. A zero-delivery poll has no rate. |
| Retry volume, mart_sync | SUM(retries) | — | Per run started, including failed attempts. Run state distinguishes failure from idle completion. No availability guarantee. |
