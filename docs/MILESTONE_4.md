# Milestone 4 · Analytics engineering and management reporting

Jun Lee defined the four-clinic workflow, questions, constraints and acceptance criteria. The assistant implemented the transformations, tests, prototype and evidence notes. This independent AI-assisted exercise uses synthetic data only. No live healthcare integration or native Tableau workbook was involved.

[Results](MILESTONE_4_REPORT.md) · [Model diagram](DATA_MODEL.md) · [Metric contracts](KPI_DICTIONARY.md) · [Dashboard gallery and Tableau instructions](TABLEAU_GUIDE.md) · [Management findings](BUSINESS_INSIGHTS.md)

## Local reproduction

From referral-desk, use the existing application environment with requirements-local.txt and requirements-browser.txt installed, local Chrome and PostgreSQL server tools. The recorded run used a separate Python 3.11 environment under .venv/bi to keep dbt dependencies separate from Streamlit. One-time setup if missing follows.

```bash
python3.11 -m venv .venv/bi
.venv/bi/bin/python -m pip install -r requirements-bi.txt
```

With the existing local pgserver tool directory under .venv/pg-tools, the complete command is

```bash
.venv/bin/python -u verify_milestone_4.py
```

With standalone PostgreSQL binaries add `--pg-bin "$(pg_config --bindir)"` using an installation that includes initdb and pg_ctl. Run as a non-root user on Unix. The optional `--analytics-only` skips the earlier milestone suite. Use the full command for acceptance.

The verifier ignores configured database URLs, starts a private socket-only PostgreSQL cluster using the project's operational schema, and creates a temporary dbt profile. It uses the seed 42 generator, a loopback simulated API and a separate in-memory SQLite CSV control. Source writes pause during builds. The original databases and benchmark exports are untouched. No cloud account is needed.

After PASS, open the printed generated/bi-… directory. Each invocation gets a new directory. Failed runs can leave partial files and must not be used. The disposable cluster and profile are removed on exit.

- **baseline/dashboard.html** opens offline. Use the tabs, filter by creation date, clinic and specialty, and reset. The HTML embeds only fields used to summarize synthetic records. PNGs alongside it capture each view.
- **baseline/target/static_index.html** contains the generated dbt catalog. Select a model and open its graph to trace dependencies. manifest.json contains the machine-readable lineage. catalog.json describes relations and run_results.json records build results.
- **baseline/** and **updated/** each contain nine CSVs, metrics.json and their own dbt build artifacts. operations.csv is the dashboard source. The other files are controls and independent operational summaries. Never combine both cuts in a single total.
- Baseline is the initial 50,000 rows as of October 11. Updated is a separate October 13 workload after two contacts, two revisions on one referral, 609 deliveries, an empty repeat and one event investigation. Contact IDs, poll IDs, runtime timestamps and timings vary. The two cuts do not constitute a longitudinal evaluation.

## How the pieces fit together

Analytics engineering turns operational records into repeatable, tested answers. A manager can ask how much work is overdue without needing to know which tables hold the latest staff instructions.

**ETL** means extract, transform and load. The importer translates and validates EHR messages before writing operational rows. **ELT** means extract, load and transform. Once those rows exist, dbt Core runs the reporting SQL inside PostgreSQL. Its PostgreSQL adapter connects to the database. dbt resolves dependencies, executes tests and generates documentation. The SQLite application remains independent.

**Dimensional modeling** starts by saying what one row means, called its grain. A fact records a case or an event. A dimension gives it context such as a clinic or a creation day. A central referral fact with several surrounding lookups is a star schema. Multiple fact tables preserve different grains. Grouping two actions into a count before joining them to a referral prevents counting that referral twice.

A **data mart** packages a particular question for reporting. For example, mart_clinic provides ready-to-compare volumes. **Lineage** traces those volumes through the current referral fact back to the operational worklist. **Metric governance** keeps definitions and tests together. Overdue uses a strict deadline and divides by pending only. Including today reproduces the earlier due queue. Tableau can read the validated detail file and recalculate ratios when filters change.

## Interview preparation

- Explain why the reporting layer reads a frozen copy of the operational schema. It avoids inconsistent counts while different models build. A production refresh would need consistent snapshots and atomic publication.
- Demonstrate a grain error with one referral, two actions and three deliveries. Describe preaggregation and the row-count tests. Show how a deliberately flipped flag was detected and rolled back.
- Trace a candidate from the unchanged public worklist to the quality dashboard. Distinguish an intentional source problem, an erroneous transformation and a false positive against the benchmark answer key.
- Explain why the clinic rankings change with the creation window and why a status share cannot measure time to completion. Demonstrate the offline prototype and state that Tableau authoring remains unverified.
- Describe Jun Lee's ownership of the problem and acceptance criteria separately from AI-assisted implementation. Keep the results scoped to the simulation.

The next evaluation should compare a documented synthetic spreadsheet workflow and the application on identical events, including corrections and failed deliveries. Define denominators and missing-data behavior before comparing. Milestone 5 has not begun.
