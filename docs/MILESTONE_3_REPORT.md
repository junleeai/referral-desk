# Milestone 3 · Worklist and application measurements

## Scope and reconciliation

Independent synthetic simulation on macOS 27.2 arm64 with Python 3.14.6, Streamlit 1.69.0, SQLite 3.53.2 and PostgreSQL 16.2. The check date was October 11, 2026. A fresh seed 42 input reproduced the original 50,000 rows. The [screen gallery](APPLICATION_GUIDE.md#screen-gallery) comes from an isolated browser session. Its API run adds three invalid deliveries for investigation without changing the current records. The separate Milestone 2 regression still uses its original 50,609 events.

| Clinic | Referrals | Pending | Overdue | Due today | Flagged | Missing documents | Duplicate rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 18,112 | 8,125 | 5,029 | 362 | 2,529 | 1,057 | 416 |
| B | 13,882 | 6,363 | 4,920 | 198 | 2,379 | 1,367 | 302 |
| C | 11,001 | 5,009 | 4,261 | 85 | 2,425 | 1,618 | 272 |
| D | 7,005 | 3,127 | 2,703 | 61 | 1,959 | 1,437 | 184 |
| All | 50,000 | 22,624 | 16,913 | 706 | 9,292 | 5,479 | 1,174 |

Pending plus 12,402 scheduled, 12,468 completed and 2,506 cancelled equals 50,000. Overdue plus due today equals the original 17,619 due. Referral ages of 0–6, 7–13, 14–29 and 30+ days contained 11,054, 11,051, 17,262 and 10,633 records. There were 686 missing identifiers and 2,521 missing codes. Flag reasons overlap. The original [pair evaluation](MILESTONE_1_REPORT.md) still applies.

## Database operations

Each cell shows median / p95 in milliseconds, 20 calls per operation per engine. Reads had one untimed warm-up each. Timings use a monotonic performance counter around the Python repository call, including parameter binding, SQL, result transfer and mapping. Tables and indexes were already present. The SQLite database was a temporary local file and PostgreSQL used a disposable local cluster on a Unix socket. The figures exclude browser, server startup, database connection and seed import.

| Operation | SQLite (ms) | PostgreSQL (ms) |
|---|---:|---:|
| First page | 74.07 / 74.98 | 9.47 / 9.98 |
| Page 501 | 115.53 / 116.63 | 238.33 / 243.15 |
| ID search | 65.95 / 68.84 | 16.51 / 16.93 |
| Combined filter | 4.17 / 4.22 | 9.05 / 10.01 |
| Overview aggregation | 143.35 / 155.56 | 204.10 / 225.93 |
| Detail | 0.02 / 0.03 | 0.26 / 0.58 |
| Save action | 0.38 / 0.63 | 0.61 / 1.01 |

The page query counts the full match set and returns 25 referrals, newest first. Page 501 skips 12,500 rows. Search used REF001640 as a case-insensitive substring. The combined filter requested overdue pending cardiology referrals in Clinic A. Detail read the selected referral, without loading its separate history tables. Save appended 20 successive attempts to that referral. Each timed write includes locking, version validation, two inserts and commit. Initial form reads were excluded.

## Browser interaction

Chrome 159.0.8154.113 through Playwright 1.66.1, 1440 × 1080 desktop, local Streamlit and SQLite. A 390 × 844 phone viewport was checked separately. Five samples per interaction. Measurements include browser interaction and local round trips up to a visible result marker. They exclude launching Chrome, preparing the dataset and starting the Streamlit server. Page, search and filter stop at the updated result count or range. They do not measure the last canvas paint.

| Interaction | Median (ms) | p95 (ms) |
|---|---:|---:|
| Load overview | 356.36 | 1011.69 |
| Next page | 214.42 | 216.73 |
| Search | 187.43 | 216.82 |
| Pending filter | 213.01 | 1066.12 |
| Open details | 111.77 | 126.91 |
| Save action | 113.99 | 121.89 |

Load measures navigation to the clinic comparison, including the first session and four reloads in the same browser. Pagination advances from the first ten rows to the next ten. Search enters REF001640. Filter selects Pending from an open menu. Detail waits for the follow-up form and submission waits for the success message. The verifier checks the destination and total of the saved notes in SQL.

The p95 is the nearest-rank observation at ceil(0.95 × n). With five browser samples it is the maximum. These are local observations with small samples, no production network, no sustained load and no comparison to a historical workflow. The database and browser tests use different page sizes and filters. Subtracting the two does not isolate UI overhead.

## Validation and fixes

- All 26 unit and integration tests passed. The two previous benchmark workflows, original CSV snapshots, Streamlit smoke checks and synchronization recovery checks passed.
- A two-writer race on each engine accepted one action and rejected the stale attempt. Twenty timed actions plus the winning action survived a source correction. The local review history remained after the flag cleared. A separate two-session AppTest rejected a stale form and discarded an unsaved form on clinic change.
- Chrome verified the Clinic A count, exclusion of a Clinic C ID, a one-record CSV download, follow-up counts, rejection visibility and navigation. The initial browser test matched an invisible table cell. Selecting a dropdown option by role fixed the test. This exposed a separate persistent status filter after reset. Explicit widget defaults corrected the count from 8,125 pending to 18,112 total for Clinic A.
- Visual inspection led to left-aligned navigation, clearer secondary text, readable UTC labels, a synthetic marker on narrow screens and explicit empty states. Only the overview received the phone-width check.
- No production or employer performance claims follow from these checks. Deep offset pagination merits further testing under load.

Reproduce with the [application verification command](../START_HERE.md#individual-checks). PostgreSQL and browser tests require the optional switches. The measured run included both.
