# Dimensional model and lineage

Read from a frozen synthetic PostgreSQL public schema. dbt writes only to analytics. Staging views expose selected columns. Other models are rebuilt tables. The diagram shows data flow, with dotted lines for logical lookup relationships. dbt's generated graph shows SQL dependencies only.

```mermaid
flowchart LR
  R[referrals] --> W[worklist]
  A[actions] --> W
  W --> S[stg_referrals] --> Q[int_queue] --> F[fact_referrals]
  Q --> D[dim_date]
  Q --> P[dim_specialty]
  C[clinics] --> K[dim_clinic]
  T[dim_referral_status] -.-> F
  P -.-> F
  K -.-> F
  D -.-> F
  A --> H[fact_followups]
  L[contact_details] --> H
  H --> Y[mart_followups]
  H -->|group by referral| O[mart_operations]
  F --> O
  D --> O
  K --> O
  O --> M[executive / aging / clinic / specialty / creation marts]
  V[review_history] --> B[fact_quality_reviews] --> U[mart_reviews]
  F -.-> B
  E[ehr_events] --> Z[stg_events] --> G[fact_synchronization_events]
  F --> G
  G -.-> B
  G --> J[mart_sync]
  N[ehr_runs] --> J
```

## Grain, keys and cardinality

The following are logical keys checked by dbt or the source schema. Full refresh replaces the tables. No warehouse key sequence or physical FK cascade is required.

| Model | One row per key | Relationship and rationale |
|---|---|---|
| dim_clinic | clinic_id | Registered clinics, including inactive ones. Display labels replace underscores. |
| dim_specialty | specialty | Observed destination name, no invented specialty hierarchy. |
| dim_referral_status | status | Four allowed labels, independent of which appear this run. |
| dim_date | created_date | Continuous creation calendar from first intake through check day. Monday week start and month start. Other clocks remain explicit fields. |
| stg_referrals, int_queue, fact_referrals | referral_id | Many to one to all four dimensions by the keys above. Only latest accepted source state. Staff next contact comes from worklist, ordered by logged time then action ID descending. |
| fact_followups | action_id | Many to one to referral_id. At most one optional contact_details row. Legacy outcomes map to Unspecified. Notes and names stay operational. |
| stg_events, fact_synchronization_events | position_id | Many deliveries per run_id and potentially per referral. Accepted, stale and unchanged events link to current referral_id. A rejected reported_id is untrusted and gets no FK. Source version alone cannot identify a delivery. |
| fact_quality_reviews | kind, item, source_stamp, duplicate_flag, revision | Many revisions per reviewed version. Referral item points to referral_id. Event item points to position_id. The stamp is source version time or event receipt time respectively. A changed candidate flag can reopen review. |
| mart_operations | referral_id | Current detail enriched with clinic and calendar plus grouped contacts. Suitable for all four dashboards. |
| mart_executive, mart_clinic, mart_specialty, mart_aging, mart_creation | check_date, clinic, specialty, age_band, created_date respectively | Separate summaries over the same detail. Missing groups have no rows. Use sums of counts to calculate weighted rates. |
| mart_followups | action_date and outcome | UTC activity counts. Distinct referrals apply within each cell only. |
| mart_reviews | kind | Latest decision per reviewed version, grouped by type. |
| mart_sync | run_id | Poll totals per run including empty polls. Compare committed delivery counts with source counters. |

Do not join the summary exports to detail. A referral with two actions and three deliveries would appear six times in a direct join. Preaggregate each child separately before any referral-level combination. Flags stay on the referral, so several problems still generate one review candidate. The original duplicate logic lives in the public view and uses non-null patient ID, clinic, specialty and creation day. These fields and inferred links do not establish identity. There is no patient dimension or issue bridge. The small fixed categories and single current slice do not justify either.

## What history exists

| Clock | Supported interpretation |
|---|---|
| created_date | Source calendar date. Group current rows into intake cohorts. Missing weeks may reflect sampling. |
| Transition and completion dates | No authoritative fields. Consecutive accepted snapshots can reveal a changed value between observations, without identifying when work occurred or intermediate states. |
| updated_at_utc / source_time | Version ordering. A correction can change it even when status stays fixed. |
| received_time and started_time | Local receipt and polling clocks. Replays, delayed versions and rejects are deliveries. |
| action_time and review_time | Actual simulator write timestamps. Count activity on UTC days. A planned next contact is a separate calendar date. |
| check_date | Scenario reference for age and overdue logic. It neither rewinds the source nor filters staff history. |

A frozen initial state and a later stress workload are exported separately. The second mixes simulated scenario dates and actual runtime audit clocks. Comparing those cuts as a trend would conflate changes in date, workload and actions. No historical backlog, cycle time, completion trend or snapshot fact is inferred. A future valid snapshot series would need a scheduled capture of all current rows and contemporaneous due rules, a unique capture ID plus referral ID, a completion marker and explicit missing-capture handling.
