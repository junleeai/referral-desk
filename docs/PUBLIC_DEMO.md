# ReferralDesk read-only demonstration

[Project overview](../README.md) · [Install locally](../README.md#read-only-demo) · [Dependency inventory](DEPENDENCIES.md) · [Study methods](EXPERIMENTAL_DESIGN.md)

## Two application entry points

| Entry point | Intended audience | Data and actions |
|---|---|---|
| [public_app.py](../public_app.py) | Public demonstration | Fixed synthetic files, filters, charts, referral browsing and CSV downloads |
| [app.py](../app.py) | Local development only | Editable training workspace with a separate database, staff actions and simulated synchronization |

Run the public app from the repository root with Python 3.14 and the root requirements.txt. Choose **public_app.py** as the only public entry point. The demo needs no database URL, Streamlit secrets, remote service, Node runtime, dbt project or incoming files. Never configure a production database or provide real records to either application.

## Guided walkthrough

1. **Executive Overview** opens on 50,000 synthetic referrals at the fixed October 11, 2026 check date. Select a clinic, specialty or inclusive creation range. The insight and download describe the selected cohort. A date filter cannot reconstruct the historical backlog.
2. **Clinic Operations** shares those filters. Select an age bar or use the clinic dropdown. Overdue share uses pending cases. Amber triangles indicate above-pooled rates. Different synthetic age windows affect comparisons.
3. **Workflow Evaluation** uses its own scenario selector. All three workflows tie in Reference. Compare Moderate with Outage and Limited. The outage and capacity panels stay fixed. Expand the matching study for a separate download. See [the complete results](WORKFLOW_COMPARISON.md).
4. **Explore referrals** shows 25 fictional orders per page. Select a clinic, status or flagged rows. Download all matching rows. The controls are independent of the two benchmark dashboards. The release excludes patient identifiers, aliases, staff history and notes. A missing-ID indicator contains only a binary flag.

## Data boundary

The public entry point imports only the analytical presentation, metric and release-loading modules from this project. The [loader](../public_data.py) accepts three fixed file names. It rejects symlinks, limits decompressed input and verifies the uncompressed bytes against pinned SHA-256 values before parsing. It never falls back to local staff files. The session cache holds only verified data. Widget selections stay within each browser session. Static file serving is disabled. Browser users cannot choose a server-side file or connection.

| Bundle member | Unit | Rows |
|---|---|---:|
| ReferralSnapshot.csv.gz | Referral, seed 42 | 50,000 |
| WorkflowRuns.csv.gz | One workflow per matched simulation seed and scenario | 1,080 |
| PairTrials.csv.gz | Matching rule within one held-out batch | 150 |

The three populations stay independent. The [release manifest](../demo_data/manifest.json) records uncompressed sizes and hashes. The local research workflow can recreate the files with `python prepare_dashboards.py` and `python build_demo.py` after installing requirements-local.txt. Compare the CSV fingerprints, since gzip output can differ across platforms. Changing the underlying release requires a review of the benchmark and expected values. No runtime regeneration occurs.

## Verification

Run `python -B verify_public.py` in the minimal environment. This checks the CSVs, status and aging distributions, paired estimates, reference tables, empty results and widgets. Negative tests reject missing or altered data and non-allowlisted names. During the public AppTest, a Python audit hook monitors attempted database connections, network operations, subprocesses, secret-file access and writes in the project. Test instrumentation is not a production sandbox.

For browser verification, use a test environment with the public requirements, requirements-browser.txt and local Chrome. Run `python -B verify_public_browser.py`. The test launches a loopback server and three independent Chrome contexts. It checks distinct downloads for separate selections, resets, responsive layouts and browser errors. It samples server RSS with ps. Reported memory excludes browser processes. These checks are a small concurrency exercise, not a capacity guarantee.

## Hosted verification

[Open the public app](https://referral-desk.streamlit.app/). It runs from the main branch of junleeai/referral-desk on Streamlit Community Cloud. Visitors can use it without a Streamlit account. If it is sleeping, use the wake control before testing.

With Chrome and the browser test dependencies above, run `python -B verify_cloud.py` from the repository root. This optional test contacts the live service, starts three fresh browser contexts and compares filtered exports with local synthetic inputs. It checks all four views at desktop, tablet and phone widths. Timing starts at navigation and ends when the total and two charts are visible. It includes network and browser delays. The test makes no changes to the deployment. Keep the offline checks separate so CI does not depend on cloud availability.

## Deployment configuration

Use the repository root [dependency file](../requirements.txt), select Python 3.14 in [Community Cloud settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and choose public_app.py. Leave secrets empty. Check the [dependency advisory](DEPENDENCIES.md), rerun tests in Linux CI and review dependency changes before hosting. Repeat hosted checks after changes. Three browser contexts cannot establish capacity or guarantee wake times. See [Community Cloud dependency handling](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

The read-only boundary protects the demonstration data. It does not provide production access control, protect an unrelated writable app launched separately, guarantee service availability or prevent visitors from saving public synthetic CSVs. The data cannot establish real clinical outcomes, staffing performance or savings.
