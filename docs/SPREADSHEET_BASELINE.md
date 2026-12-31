# Spreadsheet comparison arms

Both Python workflows model one shared four-clinic tracker indexed by referral ID. Staff can read every delivered source version. They copy the complete row, compare timestamps, retain a manual journal of versions entered accurately and reconcile a random half of IDs to the latest available message. Reconciliation can restore even an omitted intake. The simulated journal is a set of accurately captured version keys, not a feature claim about Excel history. Repairs never rewrite the journal. Both arms can succeed without errors. No extra processing penalty is assigned to spreadsheets for clinic handoffs.

**Basic.** Free-text entry, manual comparison of older versions and a sorted checklist for deadlines, missing fields and same-day repeats. The simulation assumes a staff member can see all exact matches during the scan. Positive checks can be overlooked. An invalid status typo is recorded as Pendng. Wrong but valid entries flip Pending to Scheduled and other states to Pending.

**Enhanced.** Lists prevent the invalid status typo in the model. Wrong allowed choices and skipped transfers can still occur. A timestamp guard prevents overwriting with older source versions. Staff filter computed flags. The same optimistic manual reconciliation applies. Staff deadline conflicts still require manual checking. Neither workflow is a timed Excel user study. Coauthoring, macros, version restoration, locks and Power Query may materially change the comparison.

## Excel demonstration

With the optional workbook toolchain supplied, the verifier prints the path to Tracker.xlsx in a fresh outputs/study-… folder. This is a fixed 240-record example from the reference arm, seed 5100. Basic.csv and Enhanced.csv in the generated study folder show the moderate counterparts. The Python simulation does not drive Excel for each run.

- Tracker has one editable row per referral and covers all four clinics. Filter the table at row 7. Check date C5 and default interval E5 drive the pending deadlines. G5 counts the full list even when filtered.
- B through J hold referral ID, synthetic patient ID, clinic, specialty, code, creation, status, documentation and source time in UTC. S01–S04 are fictional tokens. ODD represents a nonblank inconsistent token. No medical inference is possible.
- Enter staff next contact in K. L uses that date or the default. M labels pending work due through the check date. N flags missing ID, code or documentation. O flags same-patient, same-clinic, same-specialty, same-day candidates. Blank identifiers are excluded from matching. Keep both records until adjudication. Orange highlighting and text identify work.
- The example demonstrates filtering, dropdowns, calculations and highlighting. Manual transfer, timestamp review, journal and conflict procedures are implemented in Python. The workbook has no live connection, automated audit or write protection. Pasting can defeat validation. Formulas use bounded ranges through row 247. Expansion past this fixture requires extending and checking the ranges.

The local verifier recalculates and reopens the workbook, checks each row's flags independently, changes a deadline to the check date, then closes the case in memory and checks the warning clears. It verifies saved formulas and native table, validation, freeze and formatting structures. Microsoft Excel was unavailable for a native application test.
