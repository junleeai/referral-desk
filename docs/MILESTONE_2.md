# Milestone 2 · Simulated EHR integration

**Question.** Can a local EHR simulation update a shared referral worklist, recover after interruption and preserve staff follow-ups? The [measured run](MILESTONE_2_REPORT.md) reproduced the CSV results on SQLite and PostgreSQL. This independent AI-assisted simulation uses fictional records only.

## Architecture

```mermaid
flowchart TD
    A["Synthetic demo or seeded CSVs"] --> B["FastAPI mock EHR on loopback"]
    B --> C["Current ServiceRequest read and search"]
    B --> D["Ordered delivery feed with a fixed upper bound"]
    D --> E["Polling client and bounded retries"]
    E --> F{"Complete page and matching prefix?"}
    F -->|No| G["Log failure and retain last committed position"]
    F -->|Yes| H["Validate resource and map to nine fields"]
    subgraph Transaction["One transaction per delivery page"]
        H -->|Valid| I["Shared importer and SQL upsert"]
        I --> J["Current referrals and accepted source history"]
        H -->|Invalid| K["Rejected JSON and reason"]
        I -->|Conflict| K
        K --> L["Event audit, run counts and checkpoint"]
        I -->|Outcome| L
    end
    M["Existing CSV importer"] --> I
    J --> N["Existing SQL worklist and Streamlit UI"]
    O["Independent staff action history"] --> N
    L --> P["Review queue and run log"]
```

The [API reference and mapping](EHR_API.md) includes actual JSON examples. The browser-facing search exposes current versions. Synchronization consumes a numbered local event feed, preserving intermediate versions and refused records. Source timestamps alone could skip an event delivered late or several updates sharing a timestamp.

## Three different identifiers

- The referral ID identifies an order. Multiple orders can share a patient ID. The original duplicate review rule remains unchanged.
- The source version identifies a particular representation of that order. The shared importer compares normalized UTC timestamps. Only a strictly newer record replaces the entire source row. An older delivery is stale. An identical current version adds no history.
- The delivery number identifies a position in the append-only feed. Even repeated, stale or invalid resources receive a position and an audit outcome. A repeat poll starts after the committed position.

The API path additionally checks the canonical resource hash against previously observed non-rejected versions for the same referral. Reusing an opaque version or source instant with different content goes to review. This conservative policy can flag format-only changes. Content hashes cover the original resource, including fields that SQL does not store. CSV-only history has no original API version or hash.

## Transaction and recovery policy

1. Start a run in `ehr_runs`. Under the single-writer assumption a prior unfinished run is marked interrupted. Check the stored cursor against the last audited event. Reconstruct a missing cursor from a contiguous audit. A disagreement stops the run.
2. Fetch a page from the loopback API without holding a write transaction. Freeze the first page's upper bound. Verify the event sequence, expected page length and rolling digest before applying any rows.
3. Map each independently delivered resource. Missing optional data can become an existing quality flag. An invalid resource or conflicting version gets a reason and the complete synthetic JSON in `ehr_events`, exposed by `ehr_review`. A malformed transport page, a database error or an interrupted commit rolls back the entire unfinished page. CSV imports retain their original all-or-nothing batch policy.
4. Save all outcomes, the checkpoint and cumulative run totals in the same transaction. Resume from the last successful page. Even when a failed run has committed earlier pages, its totals describe only committed work.
5. Retry socket and HTTP transport failures plus HTTP 408, 429, 500, 502, 503 and 504. Defaults are a five-second socket timeout and three retries after the first request. The wait starts at 0.25 seconds, doubles and caps at 30 seconds. On exhaustion, polling mode records failure and waits one configured interval before trying again. Protocol and integrity errors stop the process for inspection.

There is one source, one consumer and one synchronization writer. Run the CSV watcher and EHR importer separately. The demo server is memory-backed. After publishing changes, restart with `--advanced` to restore the same sequence. If the source has moved backwards or its prefix differs, restore the compatible scenario and retry. Do not clear the checkpoint or staff tables. The client cannot repair arbitrary database or source corruption.

## Local inspection

Run `python ehr_sync.py --review` to list rejected sequences, IDs and reasons in the demo database. The small default demo has only valid deliveries. The scale verifier creates its own isolated rejection cases and removes those temporary databases on exit. The following read-only SQL works on either engine after synchronization.

```sql
SELECT started_utc, finished_utc, state, start_position, end_position,
       inserted, updated, unchanged, stale, rejected, retries, error
FROM ehr_runs ORDER BY started_utc DESC LIMIT 10;

SELECT position_id, referral_id, source_version, reason, received_utc
FROM ehr_review ORDER BY position_id;

SELECT referral_id, source_version, source_utc, received_utc, outcome
FROM ehr_events WHERE referral_id = 'REF001' ORDER BY position_id;
```

Review retains rejected JSON and reasons for manual investigation. A later corrected version is a new delivery. The earlier rejection remains visible. There is no automatic correction, resolution workflow or retention policy. The existing Streamlit quality filter covers accepted records only.

## Tradeoffs and limits

The simulation demonstrates polling, pagination and recovery with a bounded page size. Source events and the current search index live in memory. Generic search scans the index. The UI still materializes its entire worklist. Multiple writers, authentication, authorization, encrypted transport, persistent EHR infrastructure, external FHIR validation and real patient use are outside scope. The benchmark models deterministic administrative transitions and deliberately injected errors. It cannot establish clinical safety, organizational productivity or performance under production traffic.

Jun Lee supplied the four-clinic workflow and requirements. The AI assistant implemented and tested the mock, resource mappings, shared import path, synchronization audit, failure simulations and documentation. No employer data or measured employer outcomes were used.

## Interview explanation

“Each referral has its own ID. An incoming correction can update that referral without replacing a coordinator's separate notes. Each delivered item also has a sequence number. The database saves the page and its last sequence number together. If the process crashes, it resumes from the last committed page. We verified this by forcing an interruption and comparing a fresh import with incremental updates and the original CSV importer.”
