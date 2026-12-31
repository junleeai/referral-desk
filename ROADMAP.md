# Roadmap

Each milestone ends with runnable code, regression tests, an evidence note and an updated status log. Complete the next milestone on request. Do not equate design plans with implemented features.

| Milestone | Deliverable | Acceptance |
|---|---|---|
| 0 · Existing prototype | SQLite and PostgreSQL pipeline, Streamlit worklist, synthetic demo | Reference exports reproduce exactly and the UI smoke test passes. |
| 1 · Scale and quality | Seeded generator and independent benchmark | Meet [first task](docs/FIRST_TASK.md). Report misses and false alarms. |
| 2 · Simulated EHR events | Local FHIR-inspired ServiceRequest subset and mapping to the same importer | Demonstrate pagination, stable IDs, UTC versions, malformed data, retries, out-of-order delivery and staff note preservation. Document unsupported fields and status mappings. Label it a mock. |
| 3 · Worklist at scale | Filter and page records in SQL, show unresolved issues and history | Exercise 50,000 rows, filtered totals and clinic isolation in the UI. Record latency with environment details. Confirm no writes to the wrong record after switching filters. |
| 4 · Analytics | Clinic and trend exports, Tableau build guide, management dashboard | Reconcile totals with SQL, document denominators, distinguish current snapshots from events. Supply native Tableau artifacts only if actually produced and tested. |
| 5 · Evaluation | Reproducible comparison with a documented simulated spreadsheet workflow | Use identical events, explicit baseline assumptions and matched metrics. Include false alerts, missing data and limitations. No invented labor savings. |
| 6 · Portfolio | README, architecture diagram, demo capture, case study, interview notes and resume draft | Every numeric claim traces to reproducible output. Distinguish the owner's decisions from AI-assisted code. Keep publication separate. |

For a given milestone, record what was tested, what failed and how to reproduce it. If a proprietary tool is unavailable, ship its validated inputs, describe the gap and continue independent work.
