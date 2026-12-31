# Explore ReferralDesk

[Portfolio overview](README.md) · [Architecture diagrams](docs/ARCHITECTURE.md) · [Roadmap](ROADMAP.md) · [Status](docs/STATUS.md)

## Start with the read-only demonstration

Use the [public quick start](README.md#read-only-demo). The included demonstration release works without preparing data. See [the read-only design](docs/PUBLIC_DEMO.md) and [dependency notes](docs/DEPENDENCIES.md). The workflow and research instructions below use the separate developer environment.

## Choose a review path

| Interest | Start with | Inspect next |
|---|---|---|
| Healthcare operations and informatics | [Daily workflow](docs/APPLICATION_GUIDE.md) | [Follow-up definitions](docs/KPI_DICTIONARY.md) and [operational recommendations](docs/BUSINESS_RECOMMENDATIONS.md) |
| Data quality and clinical data management | [Quality benchmark](docs/MILESTONE_1_REPORT.md) | [Pair classification and leakage controls](docs/DUPLICATE_DETECTION.md) |
| Data engineering | [Event synchronization](docs/ARCHITECTURE.md#synchronization) | [API mapping](docs/EHR_API.md) and [recovery tests](docs/MILESTONE_2_REPORT.md) |
| Analytics engineering | [Dimensional model](docs/DATA_MODEL.md) | [dbt tests](analytics/tests/) and [reconciliation](docs/MILESTONE_4_REPORT.md) |
| BI and healthcare analytics | [Interactive dashboards](docs/DASHBOARDS.md) | [Clinic comparisons](docs/BUSINESS_INSIGHTS.md) and [Tableau specifications](docs/TABLEAU_GUIDE.md) |
| Data analysis and evaluation | [Controlled study](docs/MILESTONE_5_REPORT.md) | [Protocol](docs/EXPERIMENTAL_DESIGN.md), [spreadsheet assumptions](docs/SPREADSHEET_BASELINE.md) and [statistics](docs/STATISTICAL_ANALYSIS.md) |

## Run the application

Follow the [staff simulation setup](README.md#optional-local-staff-simulation). Run commands in the directory containing `pipeline.py`. Use the activated environment in each terminal. Keep `DATABASE_URL` and `TEST_POSTGRES` unset for local SQLite work. Use only synthetic records.

- **Interactive analytics.** Run `python prepare_dashboards.py` once. Open Analytics from the sidebar of either demo. The [three views](docs/DASHBOARDS.md) use fixed synthetic exports and stay independent of staff changes.
- **Small persistent demo.** The app initializes the original 12 referrals on first use. Search P101 to see two distinct orders. In Quality review, inspect REF005 and REF006. REF010 lacks a patient ID. Open REF003 in Referral details and save a fictional attempt. Choose either the CSV or API exercise below from a fresh demo. Do not mix writers.
- **Large temporary demo.** Run `python scale_demo.py` and open the address printed for port 8511. It generates seed 42, adds three rejected deliveries to exercise investigation and discards the workspace on exit. This differs from the later update workload in the [integration tests](docs/MILESTONE_2_REPORT.md).
- **PostgreSQL option.** For a persistent demonstration use an empty, dedicated local synthetic database. Supply DATABASE_URL outside the repository to all relevant processes. The connection must be able to create tables and views. Verification scripts use disposable databases instead.

### CSV exercise

With the API poller stopped, select Sync sample updates in Sync monitor. REF003 keeps its note and gains complete documentation. REF001 becomes Scheduled, REF010 gains its identifier and REF013 appears. A repeat reports four unchanged rows. The [initial](outputs/baseline.csv) and [updated](outputs/updated.csv) reference exports assume no staff edits.

For a separate command-line demonstration, run `python pipeline.py` then `python pipeline.py data/updates.csv`. The export is outputs/tableau.csv. For continuous local intake after the initial sample loads, use a fresh incoming filename and watch it.

```bash
cp -n data/updates.csv data/incoming.csv
python pipeline.py data/incoming.csv --watch
```

Replace the file atomically with a complete synthetic batch. The watcher checks every 30 seconds while running. Only newer source versions replace a row. A malformed batch or conflict at the current timestamp rolls back. Absence from a batch does not delete a referral.

### API exercise

Start with the unmodified small sample and no watcher. In separate activated terminals run `python ehr_api.py`, then `python ehr_sync.py --interval 5`. Omit the interval for a single poll. After the initial sync and a staff note on REF003, publish the local mock changes.

```bash
curl -s -X POST http://127.0.0.1:8765/mock/advance
```

After the next poll click Refresh. REF001 advances through Scheduled to Completed, REF013 arrives and is cancelled, and REF003 retains its note. Repeating the request publishes zero changes. Stop with Ctrl+C. Restart an already advanced source with `python ehr_api.py --advanced` so it matches the saved checkpoint. See [API documentation](docs/EHR_API.md) for search, pagination and rollback behavior.

## Reproduce the benchmark

`python3 verify_baseline.py` uses temporary SQLite and the standard library. For a retained 50,000-row run in a new generated directory, use

```bash
python3 generate.py --rows 50000 --seed 42 --out generated/run42
python3 evaluate.py --input generated/run42 --as-of 2026-10-11
```

Read generated/run42/report.md or summary.json. The answer key stays outside the importer. Use fresh folders for other seeds. See [benchmark design](docs/MILESTONE_1.md) and [measured reference](docs/MILESTONE_1_REPORT.md).

## Full verification

Use the activated application environment and a non-root account on Unix. The full command exercises prior milestones, the UI, disposable PostgreSQL, dbt, the controlled experiment, charts and, if explicitly enabled, an illustrative workbook. The basic app and reference check do not need all these tools.

1. Install the browser dependency with `python -m pip install -r requirements-browser.txt`. Local Chrome must be installed.
2. Provide PostgreSQL server tools including initdb and pg_ctl. The existing project workstation uses a local pgserver tool directory under .venv/pg-tools. For a standalone installation use the explicit path below.
3. Create a separate dbt environment as described in the [analytics setup](docs/MILESTONE_4.md#local-reproduction). It must provide .venv/bi/bin/dbt.
4. Use the separate [plotting environment](requirements-plots.txt) below for the [study figures](docs/MILESTONE_5.md#reproduction). This keeps the report generator independent of the public app. The optional Excel example requires a separately supplied Node runtime and @oai/artifact-tool. Enable it by appending `--node-root` with the directory containing bin/node and node_modules.

With PostgreSQL tools on your path, run these commands from the project root in the active local application environment.

```bash
python3.14 -m venv .venv/plots
.venv/plots/bin/python -m pip install -r requirements-plots.txt
python -u verify_milestone_5.py --pg-bin "$(pg_config --bindir)" --plot-python .venv/plots/bin/python
python prepare_dashboards.py
python verify_dashboards.py --browser
```

Only use outputs from a completed PASS run. The verifier prints new local directories. The bi-… folder contains baseline/dashboard.html and baseline/target/static_index.html for offline reporting and dbt lineage. The study-… folder contains experimental CSVs and figures. When enabled, the example workbook appears in outputs/study-…/Tracker.xlsx. Measurements vary across machines. The [comparison table](docs/WORKFLOW_COMPARISON.md) excludes timing.

### Individual checks

| Scope | Command from the activated environment |
|---|---|
| Interactive metrics, filters and Chrome | `python verify_dashboards.py --browser` |
| Regression suite | `python -m unittest discover -v` |
| Benchmark repeatability | `python verify_milestone.py` |
| [API and recovery](docs/MILESTONE_2.md) | `python verify_milestone_2.py --pg-bin "$(pg_config --bindir)"` |
| [Application and Chrome](docs/MILESTONE_3.md) | `python verify_milestone_3.py --browser --pg-bin "$(pg_config --bindir)"` |
| [Reporting](docs/MILESTONE_4.md) | `python verify_milestone_4.py --analytics-only --pg-bin "$(pg_config --bindir)"` |
| [Controlled comparison](docs/MILESTONE_5.md) | `python verify_milestone_5.py --study-only --plot-python .venv/plots/bin/python` |

For a disposable UI smoke test run `python check_ui.py`. For database parity alone run `python verify_postgres.py --bin "$(pg_config --bindir)"`. The API and application verifiers support SQLite alone when the PostgreSQL argument is omitted. Add `--screenshots generated/captures` with a new directory to the application command to retain local browser captures.
