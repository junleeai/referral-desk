# Milestone 3 · Referral operations at scale

[User guide](APPLICATION_GUIDE.md) · [Measured results](MILESTONE_3_REPORT.md) · [Status](STATUS.md)

The original four-team spreadsheet workflow motivated an independent, AI-assisted simulation. Jun Lee supplied the workflow, product requirements and milestone decisions. The assistant implemented the application, checks, measurements and documentation. No employer data, patient data or organizational performance claims are involved.

## Application architecture

```mermaid
flowchart TD
    A["Synthetic CSV or local EHR"] --> B["Existing pipeline and version rules"]
    B --> C["Referrals and source history"]
    B --> D["EHR runs, audit and rejected events"]
    C --> E["operations.py · SQL read model"]
    D --> E
    F["actions and contact_details"] --> E
    G["review_history"] --> E
    E --> H["app.py · six Streamlit screens"]
    H --> I["presentation.py and desk.css"]
    H --> J["workflow.py · check rendered version under lock"]
    J --> F
    J --> G
    J --> K["Conflict notice if anything changed"]
```

The app retains the original CSV and EHR importers. The existing queue and reference export path remain available for independent comparisons. Application startup adds indexes and local tables from [operations.sql](../sql/operations.sql) and initializes monitoring tables when absent. Existing actions remain readable with blank structured fields. No source migration, reset or backfill is required.

### Worklist and metrics

- SQL predicates use bound parameters. The sort expressions and quality predicates are allowlisted. Referral ID breaks sort ties. The count and requested LIMIT/OFFSET page use a single read snapshot. A clinic switch resets pagination and removes the selected referral. No list screen requests more than 100 referrals. The detail screen retrieves only one referral and its related histories. Clinic options are the four configured clinics.
- The indexed existence test checks a different referral with the same nonblank patient, clinic, specialty and creation day across the full dataset. This expresses the original grouping rule, including both members of a pair, even when filters hide a member. No automatic merge occurs. Detail shows up to 25 other matching IDs.
- The overview groups current referrals by clinic in SQL. Organization counts sum the four groups. All status shares and age percentages use all current referrals in scope. Empty denominators display a dash. Age is check date minus creation in calendar days. Later creations appear in a separate band. The check date does not reconstruct past data.
- Pending referrals use the newest staff follow-up date or creation plus seven calendar days. Overdue means strictly before the check date. Due today means equality. Upcoming means later. The previous due measure combines overdue and today. This administrative rule makes no clinical judgment.
- Source flags count distinct referrals with any missing patient ID, code, documentation or possible duplicate. Reasons overlap. Local decisions never reduce these source counts. The quality queue defaults to unresolved records. Rejected deliveries are a separate organization-wide queue because they may have no valid clinic.
- CSV generation runs only on download. It reruns the same filter and sort, including the selected clinic, against current data. The export can differ from a screen if another writer committed in between. The file includes all matching rows, neutralizes formula prefixes, and omits free-text notes and raw event payloads.

### Local decisions and competing edits

An action carries the staff alias, UTC entry time, note and next contact. A one-to-one contact_details row records outcome and assignment. Each follow-up represents an attempt, including unsuccessful outcomes. Assignment defaults to the recording alias. Local reviews are append-only and group all flags for a single referral version together. A change to the source version or duplicate indicator selects a distinct review context. Rejected-event reviews use the delivery position and receipt time. Earlier decisions remain in history. Open and Under review are unresolved. Resolved and Dismissed hide the case from that default queue. Explicitly choosing Open reopens it.

Each submit callback captures the displayed referral or event identity, source timestamp, clinic, duplicate indicator, latest action ID, review revision and navigation generation. Changing scope or navigating invalidates the old form. The save checks the selection and then reads the record again under a database lock. SQLite uses BEGIN IMMEDIATE. PostgreSQL locks the referral or event row with SELECT FOR UPDATE and reads again under READ COMMITTED. If a token changed the second submission is rejected. The form never derives its target from a new page's row number. Follow-up and metadata commit together. Only a confirmed commit produces a success message.

### Limits

This is a local synthetic application. Clinic selection is a filter. Aliases are self-reported. Staff concurrency checks cover this application path, with the original single ingestion writer assumption. SQLite serializes writers. No production authorization, multi-server coordination, EHR write-back or delivery guarantee is provided. Pages are consistent within each read, but records may move between requests. Deep offsets, substring search and aggregation still incur database work. Histories and explicit exports may use more memory than a page. The overview does not remove resolved source flags. Monitoring shows the latest 25 runs and retry counts, without retry timestamps or live push. Detailed trend analysis and Tableau remain outside this milestone.

## Beginner explanation and interview notes

A page is a small slice of a much larger list. The database first counts every matching referral, then sends one slice to the browser. The worklist can therefore report 50,000 records while showing ten. A saved staff note belongs to one referral ID. If someone edits that referral after the form opens, a second save must be reviewed before it can proceed.

- **Why separate source and local state?** A simulated EHR correction must preserve the team's notes and investigation history.
- **How did you check concurrency?** Two independent connections used the same original version. Exactly one saved on each engine. An additional Streamlit test checked a stale form and a clinic switch.
- **How do you defend the metrics?** Compare each clinic to SQL and the organization to the reproducible seed. Keep duplicate rows separate from pairs and today's deadlines separate from overdue work.
- **What do the timings represent?** The database measurements include Python query handling. Browser timings include Streamlit and local transport. Neither estimates time saved by real staff.
