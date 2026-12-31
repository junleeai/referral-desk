# ReferralDesk

**Multi-Clinic Referral Management & Healthcare Analytics Platform**

> **Synthetic data only.** This independent portfolio project has no live Epic connection, employer deployment or measured impact on costs or patient outcomes.

**[Open the live ReferralDesk demo](https://referral-desk.streamlit.app/)** · Read-only · No sign-in required

Select a clinic in **Clinic Operations** to see its workload. Then open **Workflow Evaluation** and compare Moderate with Outage. If the demo is asleep, wake it and allow time for startup.

**Which referrals need follow-up, and can staff trust the list when updates stop?**

ReferralDesk explores referral follow-up across four fictional clinics. The read-only demo shows where work accumulates, compares documentation gaps and tests how a synchronization outage changes the reliability of a follow-up list. A separate local workspace simulates staff actions and EHR ingestion.

**Jun Lee** · Independent portfolio project

**Key finding.** In the moderate-error simulation, the centralized system missed 0.07% of referrals due for follow-up. During a synchronization outage, that share rose to 20.78%. A backup worklist and a visible last-sync time are essential design priorities. [Compare all three workflows](#what-the-comparison-showed)

**Python · SQL · FastAPI · SQLite · PostgreSQL · Streamlit · Plotly · dbt Core**

Jun Lee’s work in healthcare referral administration inspired the project. The simulation explores a common coordination challenge. When staff manually copy referral updates into a shared tracker, omissions and delays can be hard to spot.

[Run the demo locally](#run-locally) · [Public demo guide](docs/PUBLIC_DEMO.md) · [Inspect the architecture](docs/ARCHITECTURE.md) · [Read the study](docs/MILESTONE_5_REPORT.md)

[![ReferralDesk executive overview showing synthetic referral status and overdue share by clinic](docs/screenshots/public/executive.png)](docs/DASHBOARDS.md)

*Executive Overview in the running Streamlit application. The two benchmark views share filters. Workflow Evaluation uses a separate controlled study.*

| Clinic Operations | Workflow Evaluation |
|---|---|
| [![Clinic comparison of pending age and documentation](docs/screenshots/public/operations.png)](docs/screenshots/public/operations.png) | [![Paired workflow comparison with outage and capacity effects](docs/screenshots/public/evaluation.png)](docs/screenshots/public/evaluation.png) |

[Explore synthetic referrals](docs/screenshots/public/explorer.png) · [Dashboard definitions](docs/DASHBOARDS.md) · [Implementation and verification](docs/MILESTONE_6B_REPORT.md)

## What the comparison showed

**What percentage of referrals due for follow-up were missing from the list?**

| Simulated condition | Basic spreadsheet | Enhanced spreadsheet | ReferralDesk |
|---|---:|---:|---:|
| Error-free processing | 0.00% | 0.00% | 0.00% |
| Moderate manual errors | 9.69% | 3.50% | 0.07% |
| Same errors, integration offline | 9.69% | 3.50% | 20.78% |

With moderate errors, ReferralDesk missed fewer due referrals. The result reversed when the integration failed and spreadsheet users could still read the source.

In the moderate scenario, **37.46% of due referrals still went uninspected** in ReferralDesk. The model capped how many cases staff could inspect. The study measured identification and inspection separately. It did not measure patient contact.

The table shows mean rates over 30 paired runs per condition. All workflows received identical inputs and were scored against a separate answer key. Batches contained 240 referrals, or 480 in the volume test. Manual errors and staffing limits were hypothetical. [Experimental design](docs/EXPERIMENTAL_DESIGN.md) · [All results](docs/WORKFLOW_COMPARISON.md) · [Paired uncertainty estimates](docs/STATISTICAL_ANALYSIS.md)

## A separate 50,000-referral benchmark

![Streamlit overview of synthetic referral volume, aging, clinic workload and quality flags](docs/screenshots/overview.png)

The synthetic snapshot for October 11, 2026 contained **22,624 pending referrals**. Of these, 16,913 were overdue and 706 were due that day. Across all statuses, 9,292 referrals had at least one quality flag. [Benchmark evidence](docs/MILESTONE_3_REPORT.md) · [KPI definitions](docs/KPI_DICTIONARY.md)

## How it works

The diagram shows the local research pipeline. The read-only demo loads three verified synthetic files produced by that pipeline. It needs no database connection.

![Synthetic data enters through a mock EHR or CSV importer. The database serves a Streamlit worklist and PostgreSQL reporting.](docs/diagrams/system.svg)

- **Ingestion.** A Python client polls a local FastAPI service using a FHIR-inspired referral format. The client saves each page, its audit trail and its restart position in one transaction. Rejected records remain available for investigation. [API and mapping](docs/EHR_API.md)
- **Coordination.** Streamlit queries SQLite or PostgreSQL for clinic worklists, due dates and history. Source updates preserve staff notes. Version checks block stale edits. [Application walkthrough](docs/APPLICATION_GUIDE.md)
- **Quality.** Missing identifiers, codes and documents trigger review. Possible duplicates stay separate. A weighted matching experiment found more repeats but generated more false positives, so the original rule remains in place. [Matching study](docs/DUPLICATE_DETECTION.md)
- **Analytics.** dbt Core transforms PostgreSQL records into tested reporting tables. Grouping contacts before joining keeps referral counts accurate. Streamlit and Plotly power three [interactive dashboards](docs/DASHBOARDS.md) with filtered CSV downloads. The [offline HTML prototype](docs/TABLEAU_GUIDE.md#html-prototype-gallery) and [Tableau preparation kit](docs/tableau/README.md) remain available. No native Tableau workbook was built or tested. [Data model](docs/DATA_MODEL.md) · [Analytics results](docs/MILESTONE_4_REPORT.md)

## Operational recommendations and limits

Monitor the last successful sync, maintain a manual fallback and size review capacity against incoming work. Compare the age of referrals across clinics before interpreting overdue rates. [Business recommendations](docs/BUSINESS_RECOMMENDATIONS.md) · [Clinic analysis](docs/BUSINESS_INSIGHTS.md)

Current statuses alone cannot establish completion dates or historical backlog. Clinic filters provide no access control. This local prototype is unsuitable for real patient data or clinical decisions.

## Development Approach

Jun Lee drew on professional referral administration experience to define the problem, workflow, requirements and acceptance criteria and to review the milestones. An AI coding assistant implemented the application, data pipelines, tests and analysis and prepared the documentation. The experiments use hypothetical assumptions and synthetic records. They do not reconstruct an employer’s workflow or measure its performance.

## Run locally

### Read-only demo

Use Python 3.14 from the repository root. No database server, credentials, data generator or EHR service is required. The locked packages include Streamlit, pandas and Plotly.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
python -m streamlit run public_app.py --server.address 127.0.0.1
```

Open the loopback address printed in the terminal. Select a clinic bar in **Clinic Operations** and return to **Executive Overview**. In **Workflow Evaluation** switch from Moderate to Outage. Run `python -B verify_public.py` to validate all three data files, calculations and read-only interactions. [Release design and verification](docs/PUBLIC_DEMO.md)

### Optional local staff simulation

Use a separate virtual environment for the write-enabled workspace. Never point a public host to `app.py`. Use synthetic inputs only.

```bash
python3.14 -m venv .venv-local
source .venv-local/bin/activate
unset DATABASE_URL TEST_POSTGRES
python -m pip install -r requirements-local.txt
python prepare_dashboards.py
python -m streamlit run app.py --server.address 127.0.0.1
```

Preparation rebuilds the fixed synthetic benchmark and controlled studies locally. Skip that command on subsequent launches. Open the local address printed by Streamlit and select **Analytics → Executive Overview** in the sidebar. The editable worklist and the fixed benchmark are independent. Stop with Ctrl+C. The demo retains changes in `referrals.db`. Run `python scale_demo.py` for the isolated large demo.

**Reproduce the evidence.** Run `python3 verify_baseline.py` without installing packages to check the original snapshots. For the full study, follow the [full verification guide](START_HERE.md#full-verification) to rebuild the SQL models, workflow study and dashboard inputs.

## Repository map

| Area | Entry points |
|---|---|
| Public demo | [Entry point](public_app.py), [verified loader](public_data.py), [release checks](verify_public.py) |
| Application and staff actions | [app.py](app.py), [operations.py](operations.py), [workflow.py](workflow.py) |
| Import and synchronization | [pipeline.py](pipeline.py), [ehr_sync.py](ehr_sync.py), [SQL schema](sql/) |
| Interactive analytics | [Data preparation](prepare_dashboards.py), [metrics](dashboards.py), [Streamlit views](dashboard_ui.py), [verification](verify_dashboards.py) |
| Reporting and evaluation | [dbt project](analytics/), [controlled experiments](study/) |
| Reproduction | [Sample inputs](data/), [reference exports](outputs/), [verification script](verify_milestone_5.py) |
| Documentation | [Reading guide](START_HERE.md), [design decisions](PROJECT_SPEC.md), [development status](docs/STATUS.md) |


## Licensing

Original project work is available under the [MIT License](LICENSE). [Dependency and attribution notes](docs/DEPENDENCIES.md) describe third-party components.
