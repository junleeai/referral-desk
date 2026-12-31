# ReferralDesk · Milestone 1 benchmark

Independent AI-assisted simulation · seed 42 · initial snapshot 2026-10-11 · follow-up check 2026-10-11.
Python 3.14.6 on macOS-27.2-arm64-arm-64bit-Mach-O with SQLite 3.50.4 in memory.

## Initial worklist

| Clinic | Referrals | Pending / referrals | Due / pending | Distinct rows for review |
|---|---:|---:|---:|---:|
| Clinic_A | 18,112 | 8,125 (44.86%) | 5,391 (66.35%) | 2,529 |
| Clinic_B | 13,882 | 6,363 (45.84%) | 5,118 (80.43%) | 2,379 |
| Clinic_C | 11,001 | 5,009 (45.53%) | 4,346 (86.76%) | 2,425 |
| Clinic_D | 7,005 | 3,127 (44.64%) | 2,764 (88.39%) | 1,959 |
| All | 50,000 | 22,624 (45.25%) | 17,619 (77.88%) | 9,292 |

## Detection against the separate answer key

| Rule | Predicted | Actual | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Duplicate pairs | 587 | 600 | 437 | 150 | 163 | 74.45% | 72.83% |
| Same-day pairs | 587 | 437 | 437 | 150 | 0 | 74.45% | 100.00% |
| Shifted pairs | 0 | 163 | 0 | 0 | 163 | unavailable | 0.00% |
| Duplicate rows | 1,174 | 1,200 | 874 | 300 | 326 | 74.45% | 72.83% |
| Missing patient ID | 686 | 686 | 686 | 0 | 0 | 100.00% | 100.00% |
| Missing code | 2,521 | 2,521 | 2,521 | 0 | 0 | 100.00% | 100.00% |
| Missing documents | 5,479 | 5,479 | 5,479 | 0 | 0 | 100.00% | 100.00% |
| Any issue (rows) | 9,292 | 9,334 | 9,051 | 241 | 283 | 97.41% | 96.97% |

TP counts correct flags, FP false alarms and FN misses. Precision divides TP by predicted and recall divides TP by actual. Zero denominators are unavailable. Each pair is unordered. The last row counts each referral once, including overlaps.

Legitimate pairs flagged by the duplicate rule were 150/150 lookalike and 0/400 different specialty.
- Example false positives include REF000169 + REF017510, REF000531 + REF017989, REF000616 + REF030491.
- Example false negatives include REF000038 + REF039253, REF000111 + REF034074, REF000666 + REF033858.

The baseline requires a matching nonblank patient, clinic, specialty and day. A changed day splits a duplicate. Two distinct orders can share every key. These results describe the injected cases only and do not establish clinical effectiveness.

## Import and recovery

| Batch | Inserted | Updated | Unchanged | Stale | Seconds |
|---|---:|---:|---:|---:|---:|
| initial | 50,000 | 0 | 0 | 0 | 0.7785 |
| initial replay | 0 | 0 | 50,000 | 0 | 0.6118 |
| updates | 1 | 1 | 1 | 1 | 0.0003 |
| updates replay | 0 | 0 | 3 | 1 | 0.0001 |

Final state matched the manifest with 50,001 referrals, 50,002 source versions and 1 staff action. The action on REF001640 survived document correction and replay. Both replays wrote zero rows. The malformed batch rolled back completely.

Pending boundary checks at snapshot ages 6 days (not due), 7 days (due), 8 days (due) passed.

Initial worklist took 0.3667 s. Total evaluation took 2.3242 s including hash checks, imports, scoring and recovery checks, excluding generation and report writing.
