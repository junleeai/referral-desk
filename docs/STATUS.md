# Development status

**Milestone 6E · [Live read-only demo](https://referral-desk.streamlit.app/).** Jun Lee selected public hosting and the synthetic-only scope. The AI assistant deployed `public_app.py` from main on Streamlit Community Cloud, fixed reset behavior across navigation and added [hosted browser verification](PUBLIC_DEMO.md#hosted-verification). The app uses a fixed synthetic snapshot without a database or EHR service. Three signed-out Chrome contexts reached the total and first two plots in 9.94, 9.78 and 9.56 seconds on one run. All four views passed checks at 1500, 834 and 390 pixels wide. Four filtered downloads matched the approved synthetic exports byte for byte. Run `python -B verify_cloud.py` with the browser dependencies to repeat. These are sample page load times. Cold starts after sleep and maximum capacity remain unmeasured. Monitor the [Pillow advisory](DEPENDENCIES.md) and retest after dependency updates.

**Milestone 6D · Public source release.** Jun Lee selected MIT licensing for original work. The release includes the synthetic dashboard bundle and a separate local research workflow. The read-only demo uses a fixed snapshot so it can run without a database. Regenerate the bundle to change the snapshot. See the [dependency review](DEPENDENCIES.md) for the outstanding upstream advisory.

**Milestone 6C.** Jun Lee specified the public safety boundaries. The AI assistant prepared and tested a separate read-only entry point. The public release contains no original development history, staff database or private configuration. The three analytical inputs retain their original uncompressed SHA-256 values. Run `python -B verify_public.py` in the public environment. See the [release guide](PUBLIC_DEMO.md) for the architecture, checks, trade-offs and optional local workflow. Local release candidate approved.

Historical milestones below describe local development. Recorded timings and test counts belong to those runs.

## Milestone 6B · Phase 2 interactive dashboards

[Live app instructions](DASHBOARDS.md) · [Implementation report and interview notes](MILESTONE_6B_REPORT.md)

Jun Lee chose the code-based implementation, defined the requirements and reviewed the Phase 1 designs. The assistant implemented and tested three synthetic dashboards, downloads, responsive layouts and the preparation workflow. The fixed releases prevent worklist edits from changing evidence. Tableau documentation and the original HTML prototype are preserved.

Rebuild with `python prepare_dashboards.py` and check with `python verify_dashboards.py --browser` in the configured environment. Checks covered 108 referral cohorts, all 12 simulation conditions, matching rules and nine Chrome layouts. The metrics describe synthetic scenarios only. The next step is review before any Git checkpoint.

## Milestone 6B · Phase 1 Tableau planning

[Design review](tableau/README.md) · [Construction guide](tableau/BUILD.md) · [Acceptance values](tableau/CHECKS.md)

Jun Lee specified the three dashboards and presentation constraints. The assistant prepared and validated the data, designed static mockups and documented construction. Use `python3 tableau/prepare.py --bi generated/BI_RUN --study generated/STUDY_RUN` with verified run folders. The snapshot and study remain separate to prevent double counting. Checks matched 50,000 referrals and 1,080 workflow observations. The visuals preserve the outage reversal and inspection limits. The Tableau kit remains optional. No native workbook is planned in Phase 2.

Jun Lee’s independent review identified incorrect pending missing patient ID counts for B and C in the acceptance documentation. The assistant corrected the table to 125, 85, 67 and 41 (318 total), added automatic CSV comparisons for Markdown, HTML and rendered clinic labels, and revised the three static designs and build guide. The CSVs are unchanged. The executive insight uses the selected cohort. A triangle and amber text identify above-pooled overdue rates. The workflow panel retains paired intervals and the simulated increase in missed identification from 0.07% to 20.78% during an outage.

Verification passed for the baseline, UI smoke test, 33 regression tests, data preparation and the [offline package build](tableau/README.md#rebuild-the-review-package). For a fast regression check run `.venv/bin/python -m unittest discover -v` with DATABASE_URL and TEST_POSTGRES unset. The browser check validates static labels only. Interview takeaway — reconciling individual clinics catches errors that a correct published total can conceal.

## Milestone 6A · Technical portfolio documentation

[Recruiter overview](../README.md) · [Technical reading paths](../START_HERE.md) · [Mermaid and SVG diagrams](ARCHITECTURE.md) · [Prioritized visual inventory](VISUAL_CHECKLIST.md)

- Jun Lee defined the career audiences and evidence requirements. The assistant reviewed the code and reports, rewrote the entry points, rendered the diagrams and prepared a visual checklist. Code, fixtures, model definitions and study assumptions are unchanged.
- The opening comparison pairs the moderate result with the outage case. The separate seed 42 snapshot addresses scale. In an interview, explain why a current source record can still go uninspected when the review queue exceeds staff capacity.
- Local verification passed with `.venv/bin/python -u verify_milestone_5.py`. All 30 Python tests and 62 dbt tests per build passed. Recalculated rates from runs.csv and counts from executive.csv matched the README. Local link checks, offline SVG rendering and desktop and mobile README previews passed. GitHub rendering was not tested.
- The approved refinements standardize the ReferralDesk name, feature a synthetic HTML dashboard preview and separate the development disclosure from the introduction. The checklist records proposed future work only. Native Tableau authoring, real-world performance and patient outcomes remain outside the evidence.

## Milestone 5 · Controlled workflow evaluation

[Methods and setup](MILESTONE_5.md) · [Results and interview notes](MILESTONE_5_REPORT.md) · [Paired statistics](STATISTICAL_ANALYSIS.md) · [Business recommendations](BUSINESS_RECOMMENDATIONS.md)

- `.venv/bin/python -u verify_milestone_5.py` passed the complete earlier verification, 30 Python tests, 62 dbt tests per cut, 1,080 workflow observations and 200 matching observations including development. Non-timing outputs reproduced across two runs.
- The central arm identified more due work under moderate errors, tied with error-free trackers and performed worse during an outage. Staffing limited inspection. The weighted matcher generated extra review burden. The existing operational rule is unchanged.
- The Excel example passed formula, reopen and structural checks. Native Excel was unavailable. Synthetic assumptions cannot establish actual human workload, historical employer results or patient outcomes.
- Jun Lee defined the problem and research priorities. The assistant implemented and verified the simulation, workbook, analysis and reports. The next step after review is portfolio packaging with reproducible evidence, explicit assumptions and counterexamples. Publication requires separate authorization.

## Milestone 4 · Analytics and business intelligence

[Setup](MILESTONE_4.md) · [Measured report](MILESTONE_4_REPORT.md) · [Dashboard gallery](TABLEAU_GUIDE.md) · [Business findings](BUSINESS_INSIGHTS.md)

- `.venv/bin/python -u verify_milestone_4.py` passed the prior milestones, 26 Python tests, 62 dbt tests on each of two builds, CSV checks and four offline dashboard views in Chrome.
- 20 models produced nine exports per cut. Baseline build 3.827 seconds. The 50,000-row baseline reconciled to 16,913 overdue, 706 due today and 9,292 flagged. The 50,001-row second cut retained 50,609 deliveries separately.
- Tableau was unavailable. The HTML prototype, Tableau setup guide and data exports are ready for review. Creation cohorts are supported. Historical backlog and completion dates remain unavailable.
- Jun Lee defined the goals and workflow. The assistant implemented and verified the models, dashboards and documentation. After review, the next roadmap item is a matched synthetic spreadsheet comparison.

## Milestone 3 · Scalable referral application

[User guide](APPLICATION_GUIDE.md) · [Design and architecture](MILESTONE_3.md) · [Latency and tests](MILESTONE_3_REPORT.md)

Six screens now use paginated SQL reads, server-side filters, deferred exports and version-checked staff actions. Source flags and local review decisions remain separate. The CLI, sync pipeline, historical benchmarks and reference exports are unchanged. The existing AppTest smoke workflow now follows the new navigation and checks totals against SQL. Additional sessions test stale submission and clinic switching.

- `python3 verify_baseline.py` matched both reference snapshots. The activated environment ran all 26 tests and the disposable UI checks.
- `python verify_milestone_3.py --browser --pg-bin <server-bin-directory>` exercises the previous milestones, 50,000-row SQL workloads, concurrent edits and a Chrome demo. The [report](MILESTONE_3_REPORT.md) records settings and measured timings.
- Browser checks exposed stale status selection after reset. Explicit defaults fixed it. The clinic check now verifies the full Clinic A count of 18,112 and excludes an out-of-scope Clinic C record. Eight screenshots, including the mobile overview, are in the user guide.
- Limitations include the single source writer, self-reported staff aliases, local simulation, offset pagination and small browser samples. Clinic scope is not access control. GitHub Actions was not run.

Jun Lee defined the operational scenario, features and acceptance criteria. The assistant implemented and verified the application and prepared the documentation. Next, after review, plan the Milestone 4 exports and Tableau workflow with separate snapshots and events.

## Milestone 2 · Simulated EHR events

[Design and architecture](MILESTONE_2.md) · [API and mapping](EHR_API.md) · [Performance and failure evidence](MILESTONE_2_REPORT.md)

- The mock exposes a current ServiceRequest search and a separate ordered event feed. The poller reuses the CSV source writer. The worklist duplicate rule, app, original fixtures, reference exports and Milestone 1 generator remain unchanged.
- `python3 verify_baseline.py` passed before and after the integration. In the project environment, `python -m unittest discover -v` passed all 18 tests. Standard-library-only discovery still runs the original eight tests and skips the API module when dependencies are absent.
- `.venv/bin/python verify_milestone_2.py --pg-bin <server-bin-directory>` passed with temporary PostgreSQL 16.2 binaries from pgserver and SQLite 3.53.2. The command also ran the Milestone 1 verifier and Streamlit smoke test. Both 50,000-row initial imports and 609-event increments reconciled with CSV. A clean rebuild matched 50,609 audit outcomes on each engine. Three rejected payloads were retained for review per run.
- A controlled checkpoint failure rolled back five uncommitted events on both engines. Reopening from position five produced 12 accepted versions after seven more events. The disposable CLI demo also resumed from 18 without new events. All four JSON examples matched loopback responses. The original 50,000-row PostgreSQL comparison also passed with the shared cluster helper. GitHub Actions was not run.
- The mock runs on loopback and assumes a single writer. The client defaults to the local SQLite app database. Full FHIR support, production access controls and UI latency at scale remain unverified. The collected timings cover synchronization only.

Jun Lee supplied the workflow and acceptance requirements. The AI assistant implemented the local API, mapping, synchronization, tests and documentation. The results describe an independent synthetic simulation.

**Milestone 2 handoff, since implemented.** Move filtering and pagination into SQL. Reconcile clinic totals before paging, surface unresolved review items and test that changing filters cannot redirect a staff action to another referral. Measure UI response times with the 50,000-row fixture.

## Milestone 1 · Scale and quality

[Acceptance criteria](FIRST_TASK.md) · [Measured report](MILESTONE_1_REPORT.md) · [Assumptions and interview note](MILESTONE_1.md)

The original 12-row demonstration, SQL, importer and UI remain intact. Seed 42 produced 50,000 distinct referrals. The initial queue contained 22,624 pending, 17,619 due and 9,292 flagged for review. The unchanged duplicate rule found 437 correct pairs, flagged 150 legitimate pairs and missed 163 shifted pairs. Its precision was 74.45% and recall was 72.83%. For any issue at the referral level the figures were 97.41% and 96.97%.

| Local check | Observed outcome |
|---|---|
| `python3 verify_baseline.py` | Passed before and after the changes. Both full snapshots matched. |
| `python3 generate.py --rows 50000 --seed 42 --out generated/run42` | 0.319 s on the recorded run, including comparison against existing identical inputs. |
| `python3 evaluate.py --input generated/run42 --as-of 2026-10-11` | 2.3242 s on Python 3.14.6, macOS 27.2 arm64, SQLite 3.50.4 in memory. Initial import took 0.7785 s and worklist computation 0.3667 s. |
| `python3 -m unittest discover -v` | All 8 tests passed with database environment settings unset. |
| `python3 verify_milestone.py` | Two isolated 50,000-row runs matched across all seven files except timings. Seed 43 changed the initial CSV. |
| `.venv/bin/python3 check_ui.py` | Streamlit smoke test passed on the disposable demo, including a staff action, sync and clinic filter. |
| `.venv/bin/python verify_postgres.py --bin <server-bin-directory>` | Disposable PostgreSQL 16.2 matched all initial SQLite metrics and synchronization checks at 50,000 rows. The original PostgreSQL workflow also passed separately. |

The initial replay accepted no new versions. The mixed batch produced one insert, one correction, one unchanged and one stale event. Its replay produced three unchanged and one stale. The database finished with 50,001 current rows and 50,002 source versions. One complete staff action survived. The invalid third CSV line rolled back the preceding insert and left both source tables and staff history unchanged. Pending ages six, seven and eight days returned false, true and true for due.

During testing, reloading sorted JSON reordered the Markdown rules and examples. The report now renders in a fixed order. Regression checks compare saved summaries with the rendered report. No detection rule was tuned. Local PostgreSQL executables were supplied by a temporary pgserver installation. No existing database connection was used. GitHub Actions was not run.

Jun Lee defined the workflow and project requirements. The AI assistant implemented generation, evaluation, reproducibility checks, tests and documentation. These results cover a controlled simulation and a single writer. UI performance at scale and clinical effectiveness remain unmeasured.

**Milestone 1 handoff, since completed.** Add a local, explicitly mock ServiceRequest feed. Map stable referral IDs, UTC timestamps and documented statuses to the same importer. Test pagination, retries, delayed events, malformed payloads and staff history preservation against the existing CSV results before adding more UI work.

## Milestone 0 · Original packaged baseline

The packaged starting point was checked on Python 3.12 with a fresh virtual environment.

| Command | Result |
|---|---|
| python3 verify_baseline.py | Passed. Initial 12 referrals, 4 due, 5 for review. Updated 13 referrals, 3 due, 4 for review. Both full snapshots matched. |
| python3 -m unittest discover -v | Passed. SQLite import, duplicate flags, version replay, note retention and rollback. |
| python3 check_ui.py | Passed. Streamlit AppTest saved a follow-up, synchronized a batch and filtered Clinic A. |

The original pipeline also passed an earlier PostgreSQL 16 workflow check. PostgreSQL was not rerun in this packaging pass. GitHub Actions is configured but has not run on GitHub. AppTest checks UI behavior without browser screenshots.

## Design note

A patient may have several referrals. Matching on referral ID prevents a later dermatology referral from replacing an existing cardiology referral. Matching patient, clinic, specialty and day can identify suspicious records with different IDs. This is a review heuristic that may miss shifted dates or flag legitimate orders.

The owner supplied the four-clinic workflow and operational pain points. The assistant created the synthetic data, prototype, tests and handoff materials. The workflow is independent of the employer. Portfolio claims must reflect the owner's actual contributions and verified outcomes.
