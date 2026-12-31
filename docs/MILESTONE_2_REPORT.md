# Milestone 2 · Measured integration results

**Result.** Both database engines reproduced the same current records and accepted source history as the CSV importer. A fresh rebuild reproduced the incremental event audit, including all three rejected resources. The comparison excludes run IDs and receipt times. One staff action was preserved on the incremental path. A rebuild from the EHR alone cannot recreate local staff actions.

## Recorded run

Python 3.14.6 on macOS 27.2 arm64, FastAPI 0.169.1, Uvicorn 0.58.0. SQLite 3.53.2 ran in memory. PostgreSQL 16.2 used private local Unix sockets and temporary on-disk clusters. The mock ran on loopback in a server thread. Each poll requested at most 500 events per page.

| Engine and phase | Events | HTTP pages | Seconds | Events/s |
|---|---:|---:|---:|---:|
| SQLite initial | 50,000 | 100 | 3.9668 | 12,604.6 |
| SQLite incremental | 609 | 2 | 0.0455 | 13,376.5 |
| SQLite idle repeat | 0 | 1 | 0.0012 | — |
| SQLite fresh rebuild | 50,609 | 102 | 4.5718 | 11,069.9 |
| PostgreSQL initial | 50,000 | 100 | 13.8104 | 3,620.5 |
| PostgreSQL incremental | 609 | 2 | 0.1502 | 4,055.0 |
| PostgreSQL idle repeat | 0 | 1 | 0.0035 | — |
| PostgreSQL fresh rebuild | 50,609 | 102 | 14.9107 | 3,394.1 |

Elapsed time covers one complete sync call, including synchronization table initialization, HTTP requests, JSON mapping, validation, audit, checkpointing and commits. Generation, source publication, initial database connection, UI rendering and independent reconciliation are excluded. Rates divide delivered events, including rejections and repeats, by unrounded elapsed seconds. The table shows one measured run. Workloads and storage differ, so timings do not establish production performance or a database speed advantage.

## Reconciled counts on each engine

| Phase | Inserted | Updated | Unchanged | Stale | Rejected | Final cursor |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 50,000 | 0 | 0 | 0 | 0 | 50,000 |
| Incremental | 1 | 601 | 2 | 2 | 3 | 50,609 |
| Idle repeat | 0 | 0 | 0 | 0 | 0 | 50,609 |
| Fresh rebuild | 50,001 | 601 | 2 | 2 | 3 | 50,609 |

The initial events came from Milestone 1 seed 42. The next 609 comprised the original four mixed updates, 400 scheduled orders, 100 cancellations, 100 subsequent completions, a repeat, a delayed older version and three deliberately invalid resources. The three rejection cases were conflicting content at the same version, missing subject and the wrong resource type. They stayed in the review queue. These are test inputs, with no assumed real-world incidence.

There were 50,001 current referrals and 50,602 accepted source versions after both paths. The 601 updates include multiple transitions on the same IDs. The idle repeat added no referral, version or event. Each poll records its own run. No retries were needed in the timed scale phases.

## Controlled failure and regression checks

- All 18 unit and integration tests passed in the project environment. The original snapshots, both 50,000-row reproducibility runs, second-seed check and disposable Streamlit smoke test passed. The original eight tests also passed without API packages, where the HTTP module is skipped.
- A controlled exception after saving position 10 but before committing page two left five committed referrals and cursor 5. SQLite resumed the remaining seven in 0.0032 s and PostgreSQL in 0.0055 s. Each finished with exactly 12 history rows.
- A separate disk-backed SQLite test exhausted two retries after page one, closed the database, reopened it and imported the remaining seven. A missing pointer recovered from the audit. A contradictory pointer stopped synchronization.
- The HTTP test delayed a response beyond a 0.12 s socket timeout and returned two HTTP 503 responses. The next request succeeded. An injected sleep recorder verified requested delays of 0.2, 0.4 and 0.8 seconds without waiting through those delays.
- Tests also covered exact and partial pages, a changing source during pagination, empty pages, malformed envelopes, changed or truncated feeds, invalid payload retention, offset timestamps, stale arrivals, version reuse, note preservation and terminal statuses.
- A separate disposable CLI run observed 12 inserts, then one insert and five updates on the next poll. Restoring the advanced source and restarting at cursor 18 produced zero new events.

Reproduce with `python verify_milestone_2.py --pg-bin "$(pg_config --bindir)"` from an activated environment with local PostgreSQL server tools. Without `--pg-bin` the command runs the SQLite path and explicitly skips PostgreSQL. See [design and limitations](MILESTONE_2.md).
