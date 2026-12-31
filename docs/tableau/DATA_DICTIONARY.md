# ReferralDesk data dictionary

[Phase 1 overview](README.md) · [Calculations](CALCULATIONS.md) · [Expected results](CHECKS.md)

Use two independent UTF-8 comma-delimited text sources with a header row. Blank CSV cells mean null. Never join, relate, blend or union the two sources. Their populations have no shared key. Neither source contains a patient identifier, staff alias or note. Keep original captions for the formulas.

## ReferralSnapshot.csv

**Use for Executive Overview and Clinic Operations.** Exactly one row per Referral ID in the seed 42 initial PostgreSQL dbt mart_operations export, 50,000 rows as of October 11, 2026. A contact would already be grouped by referral upstream. This baseline has no staff overrides. All flags are required whole numbers with 1 for true and 0 for false. SUM each flag after filtering. A row can have multiple flags. Rates use aggregate counts, never averages of clinic rates.

| Column | Tableau type and role | Source and meaning |
|---|---|---|
| Referral ID | String dimension | referral_id. Required unique synthetic order key. Use to count cases. |
| Clinic | String dimension | clinic. Clinic A through Clinic D. |
| Specialty | String dimension | specialty. Cardiology, Dermatology, Neurology or Orthopedics. |
| Created Date | Date dimension | created_date. Inclusive intake cohort filter. ISO date. |
| Check Date | Date dimension | check_date. Fixed reporting reference. Never substitute TODAY(). |
| Status | String dimension | status. Pending, Scheduled, Completed or Cancelled. Exactly one current state. |
| Age Days | Whole measure | age_days. Check Date minus Created Date in calendar days. Average for selected populations. Do not sum to represent a waiting time. |
| Age Band | String dimension | age_band. Inclusive groups 0–6, 7–13, 14–29 and 30+. Preserve the en dash. |
| Due Date | Date dimension | due_date. Blank for nonpending. Creation plus seven calendar days on this cut. The application allows a later staff instruction to override the default. |
| Pending Flag | Whole measure | pending. Status is Pending. Includes missing identifiers. |
| Overdue Flag | Whole measure | overdue. Pending and due before Check Date. |
| Today Flag | Whole measure | today. Pending and due exactly on Check Date. Mutually exclusive with Overdue Flag. |
| Quality Flag | Whole measure | flagged. Any of the following four issues. Each affected row contributes once. |
| Missing Docs | Whole measure | documents. Documentation marked incomplete. No individual document types. |
| Missing ID | Whole measure | missing_id. Patient identifier absent. Prevents the normal staff contact action. |
| Missing Code | Whole measure | missing_code. Diagnosis token absent. Populated values can still be incorrect. |
| Duplicate Flag | Whole measure | duplicates. Same nonblank patient, clinic, specialty and creation day. Both rows count. No pair key or adjudication. |

**Lineage.** The operational worklist supplies current versions and the original duplicate rule. dbt derives deadlines and flags, then enriches the referral fact with clinic and calendar labels and preaggregated contact counts. The preparation step selects and renames columns. Five summary marts check the results by clinic, age band, specialty, creation date and overall. The updated cut contains 50,001 current records and is deliberately excluded. Never append its rows to this snapshot.

## WorkflowRuns.csv

**Use for Workflow Evaluation only.** One simulated batch per Scenario × Seed × Workflow. All three fields form the key. There are 12 conditions × 30 seeds × 3 arms = 1,080 rows. The seed identifies a matched batch within a scenario. Each arm saw the same source payload and gold due denominator. Seeds are reused across conditions. A mark for one workflow and scenario averages 30 per-run rates. Using SUM(numerator)/SUM(denominator) would weight the missed rate by batch due count.

| Column | Tableau type and role | Meaning and aggregation |
|---|---|---|
| Scenario | String dimension | Condition code listed below. No implied chronological order. |
| Seed | Whole dimension | 5100–5129. Use COUNTD for run counts. Never sum. |
| Workflow | String dimension | Basic Excel, Enhanced Excel or ReferralDesk. Mapped from Basic, Enhanced and Central. Excel arms simulate staff behavior in Python. |
| Batch Size | Whole measure | records. 240 per arm and seed, 480 for Volume. Use MIN for labels within one condition. |
| Correct Status | Whole measure | correct. Current status agrees with the key. Missing rows fail. |
| Matched Records | Whole measure | matched. Every source field and the authorized next-contact value agree with the key. |
| True Due | Whole measure | due. Gold referrals pending and due by hour 32, including missing IDs. All delivered batches have positive denominators. |
| Missed Due | Whole measure | missed. True due cases absent from the identified list before applying inspection limits. |
| Uninspected Due | Whole measure | uninspected. True due cases outside inspected slots, including missed cases. Never add Missed Due to this count. |
| Inspection Slots | Whole measure | Scenario input. 60 follow-up slots, 15 in Limited. The quality queue has a separate equal budget. Use MIN for labels within a condition. |
| Status Gap | Decimal measure | Central minus Enhanced correct-status fraction for this scenario and seed. |
| Miss Gap | Decimal measure | Central minus Enhanced missed-due fraction for this scenario and seed. Negative favors Central. |
| Reconciliation Gap | Decimal measure | Central minus Enhanced fully matched fraction for this scenario and seed. |
| Inspection Gap | Decimal measure | Central minus Enhanced uninspected fraction for this scenario and seed. Negative favors Central. |

The four gap columns are populated only on ReferralDesk rows. Null on spreadsheet rows is intentional. Preparation matches the Enhanced record by scenario and seed before subtraction. Use the paired observations directly. Never subtract independently constructed confidence intervals or fill blank gaps with zero. Positive accuracy and reconciliation differences favor ReferralDesk.

### Scenario key

| Code | Hypothetical changes |
|---|---|
| Reference | No injected manual errors. Capacity is still limited. |
| Low / Moderate / High | Manual error parameter p = 1% / 5% / 15% for eligible opportunities. This is not a measured error rate. |
| Volume | Moderate with twice the records and unchanged slots. |
| Delayed | Moderate with half of otherwise eligible staff requests delayed in expectation. |
| Concurrent | Moderate with competing deadline edits. |
| Outage | Moderate with the central change poll unavailable through scoring. Manual source remains accessible. |
| Offline | Same outage with zero manual error. |
| Limited | Moderate with 15 slots per queue. |
| NoSkip / NoTypo | Exploratory moderate variants disabling transfer omissions or status transcription mistakes respectively. |

**Lineage.** runs.csv supplies observed counts. summary.csv validates all arm means and paired contrasts. clinics.csv is a separate subpopulation rollup. pairs.csv evaluates separate families and matching rules. Basic.csv and Enhanced.csv are illustrations for a single seed. Do not attach any of these to WorkflowRuns. Manual assumptions, auditing and the timeline are defined in the [protocol](../EXPERIMENTAL_DESIGN.md).

## Boundaries

Neither file can establish real outreach, patient outcomes, clinical urgency, staff productivity, savings, completion dates, conversion through time or historical backlog. There is no matched clinic breakdown for every workflow measure here. Avoid clinic filters on the experiment. Source flags cannot measure review resolution, code correctness or duplicate pair precision. Workload counts suggest what to investigate, without attributing delays to a clinic. Source update, simulation cutoff, referral creation and contact times are different clocks.
