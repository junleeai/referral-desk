# Milestone 1 • Can the review queue be trusted at scale?

Start with the unmodified benchmark and read the reference SQL. Keep the 12-row demonstration available. Implement the items below as one locally runnable milestone.

## Required interface

From the repository root these commands should work after implementation.

```bash
python3 verify_baseline.py
python3 generate.py --rows 50000 --seed 42 --out generated/run42
python3 evaluate.py --input generated/run42 --as-of 2026-10-11
python3 -m unittest discover -v
```

## Generate events and truth

1. Produce 50,000 initial rows with distinct referral IDs, all four clinics and repeat patients. Keep timestamps at or before the snapshot. Use the existing CSV header and synthetic conventions. Inject realistic variation in volume, wait time and document completeness. State all rates as simulation assumptions.
2. Generate independent truth labels at creation time. Include duplicate pairs with the same day and small date offsets. Include legitimate same-day referrals, including different specialties and lookalikes. Use isolated synthetic patient groups for controlled pairs to prevent accidental label collisions. One pair consists of two distinct referral IDs. A replay has the same ID. Keep labels separate from importer inputs.
3. Include missing patient IDs, missing codes, missing documentation and overlapping flags. Include pending referrals just below, on and above the seven-day boundary. Use a separate malformed batch to test atomic rejection.
4. Provide separate update events with known insert, update, unchanged and stale counts. Include a correction that preserves an existing staff action. Output a manifest with seed, configuration, file hashes, denominators and expected counts. An identical seed and options must reproduce the input bytes.
5. Keep all generated data below the selected output directory. Never replace the bundled fixtures. Reject unsafe paths to reference data.

## Evaluate

- Use an isolated temporary database. Save summary JSON and a human-readable report. Compare imported row counts and staff history against the manifest. Reimport to prove idempotence.
- Measure duplicate detection at the unordered referral-pair level. Never infer a pair from two unrelated flagged rows. Compare predicted pairs to the generator labels. Keep the baseline heuristic unchanged for the first report.
- Report TP, FP, FN, precision and recall by rule, plus distinct flagged rows and clinic-level pending and due shares. Show denominators and mark undefined ratios as unavailable. Break out same-day versus shifted duplicates. Include example errors with fictional IDs.
- Compare complete outputs across two identical seeded runs apart from timings. Check a second seed changes the sample. Record runtime and database version. Test small fixtures automatically. Run the full 50,000-row workflow locally at least once.
- Document why a missed cross-day duplicate or a false alarm is possible. Separate benchmark performance from clinical effectiveness. Keep only the compact measured report under docs. No predetermined target recall or improvement.
