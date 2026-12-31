# ReferralDesk · Application guide

This guide covers the local write-enabled application. For the read-only entry point see the [public demo guide](PUBLIC_DEMO.md). Use fictional information only. Activate the environment described in the [README](../README.md). Run from the directory containing app.py.

| Workspace | Launch | Data lifetime |
|---|---|---|
| Small demo | `python -m streamlit run app.py --server.address 127.0.0.1` | With DATABASE_URL unset, referrals.db retains staff changes and the bundled 12 rows load on first use. |
| 50,000-row demo | `python scale_demo.py` | Temporary SQLite database at [localhost port 8511](http://127.0.0.1:8511) through Streamlit. Wait for the local server message. Stopping the process discards changes. |

The large demo uses the seed 42 input and a private mock API to deliver 50,000 valid records and three deliberate rejected events. It ignores any configured database URL. Neither the sample updates nor the extra status workload from the Milestone 2 timing run are applied. The small demo supports the separate local EHR poller. Do not mix the CSV sample update and the poller at the same time.

## Analytics

Prepare once with `python prepare_dashboards.py`. Open **Executive Overview**, **Clinic Operations** or **Workflow Evaluation** in the sidebar. These views use verified synthetic snapshots. Worklist scope, dates and staff edits stay independent. The benchmark controls carry across the first two views. The scenario selector belongs only to the experiments. See [interactive instructions and screenshots](DASHBOARDS.md).

## Daily workflow

1. **Overview** shows the current clinic scope. The sidebar check date defaults to October 11, 2026. Compare overdue and due-today counts with the clinic table. The sidebar collapses on narrow screens. Expand the top-left control to navigate.
2. **Referral worklist** searches referral or patient IDs by partial text. Press Enter to apply. Set specialty, status, flag, creation range, follow-up timing and sort. Both dates are inclusive. Reset filters restores the list defaults and retains the global clinic and check date. Use the sort menu for all results. Column-header sorting only affects the visible grid. Choose 10, 25, 50 or 100 rows, move between pages or enter a page number. Export CSV downloads all matches.
3. **Follow-ups** shows pending records. Choose overdue, today or upcoming. Open a row or choose its ID below the grid and use Open details. On narrow screens scroll the grid horizontally. The local assignment and last contact columns refer to the latest attempt.
4. **Referral details** also accepts an exact, case-sensitive ID. Check the ID and clinic in the source panel before saving. For a pending order with a patient ID, enter an alias, outcome, assignment, note and next contact. Wait for confirmation and check history. Local fields stay separate from the simulated EHR. Where a patient ID is missing, follow-up is disabled. A conflict requires checking the new values before resubmitting. Changing the clinic or page discards unsaved forms.
5. **Quality review** lists unresolved source flags. Inspect the reason and any matching duplicate IDs in details. Document a decision and save. Use All states to reopen a resolved or dismissed case. Decisions apply to the referral's current set of flags. They never fill missing codes, combine orders or edit the source. Rejected events have their own selector, original JSON and review history.
6. **Sync monitor** reports the latest attempted API poll, last successful poll, retry counts and pending investigations across all clinics. Refresh to see changes. Open Review rejected events to inspect failures. For the original 12-row demo, Sync sample updates imports the four CSV events without generating an API log entry. The separate [API guide](EHR_API.md) covers restart behavior.

## Screen gallery

[Overview](screenshots/overview.png) · [Worklist](screenshots/worklist.png) · [Follow-ups](screenshots/followups.png) · [Details](screenshots/details.png) · [Quality review](screenshots/quality.png) · [Rejected events](screenshots/investigations.png) · [Monitor](screenshots/sync.png) · [Mobile overview](screenshots/mobile.png)
