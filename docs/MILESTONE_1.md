# Milestone 1 · How the review queue was tested

**Decision.** Keep duplicate alerts for manual review. In the [recorded run](MILESTONE_1_REPORT.md), the rule found 437 of 600 injected duplicates and raised 150 false alarms. Automatically merging records on this evidence would combine legitimate referrals. The SQL, importer, app, original samples and reference exports are unchanged.

## How to read the test

The generator writes a separate answer key as it creates orders. For every controlled pair it first decides whether the two orders describe one intention or two. Both have distinct referral IDs. A replay sends an existing ID and version again. Only the CSV batches enter the importer.

The SQL view marks individual rows. The evaluator forms unordered pairs only among marked rows sharing the view's exact nonblank patient, clinic, specialty and creation day. It compares those pairs with the answer key. Pair A+B counts once even if B appears first. No flagged row is deleted. A separate row score counts each referral with any issue once.

- **Precision** asks how many alerts were correct. Of 587 suspected pairs, 437 were injected duplicates.
- **Recall** asks how many known problems surfaced. The 163 missed pairs had creation days one to three days apart. For example, REF000038 and REF039253 fell in separate SQL groups.
- **False alarms** arose because two genuine orders such as REF000169 and REF017510 shared all four matching fields. A shared patient alone never triggers this rule.
- **Overlap** explains why 326 missed duplicate rows led to only 283 missed reviews. Another issue brought 43 of those rows into the queue. Likewise, 59 of the 300 rows in false pairs independently needed review.

The initial queue is scored before staff activity and updates. Pending share uses all referrals in a clinic. Due share uses pending referrals. A missing denominator becomes JSON null and “unavailable” in Markdown. The check date changes only the seven-day calculation. The clock does not reconstruct past records.

## Simulation assumptions

These choices are fictional inputs. None estimate an employer's workflow or a clinical population.

| Clinic | Selection weight | Age in calendar days | Chance of missing documents |
|---|---:|---:|---:|
| A | 36% | 0–20 | 6% |
| B | 28% | 0–35 | 10% |
| C | 22% | 0–50 | 15% |
| D | 14% | 0–65 | 21% |

- Ages are uniform within each range on 2026-10-11. Age represents elapsed time since creation. It is a proxy for waiting time on pending rows. Initial updates occur between 08:00 and 17:59 UTC on creation day, at minute intervals. A shifted partner can be up to three days older.
- Four specialties are equally likely with one illustrative code each. Status probabilities are 45% pending, 25% scheduled, 25% completed and 5% cancelled, independent of age. Missing code probability is 5%. An unpaired patient ID has a 1.5% chance of omission. Missing fields are drawn independently and can overlap.
- Per 1,000 initial rows, allocate 12 duplicate pairs, three legitimate lookalike pairs and eight legitimate pairs with different specialties. Round down with at least one pair of each scenario. Guarantee one same-day and one shifted duplicate, then shift 30% in expectation of remaining duplicates by a uniform one to three days. Each pair gets an isolated, visible patient ID and a shared clinic. Other patients occur once. This excludes ambiguous multi-order clusters and missing identifiers within pairs.
- Four fixed pending rows cover ages six, seven and eight days plus a nine-day row missing all three fields. The eight-day row starts without documents. Its staff action sets the next contact for October 14. The mixed batch fixes that row, inserts another referral, repeats an unchanged version and sends an older cancellation. The malformed batch attempts a valid insert before an invalid clinic. These are deliberately small transaction tests.
- The manifest records the seed, configuration, input hashes, label counts, expected sync results and action. Reuse the same Python version and generator for byte comparisons. The database creates an action ID and actual entry time, which are checked within each run and omitted from persistent results.

## Tradeoffs and limits

The simulation isolates errors so the answer key stays unambiguous. It omits free text, identity resolution, realistic correlations and clinical validation. Perfect missing-field detection here measures simple blanks and document flags. Neither code accuracy nor clinical urgency was evaluated. The baseline uses an exact day, so widening the window would require new negative controls and a separate evaluation.

The benchmark materializes the worklist and copies database state to verify rollback. Timings are local observations from one process. They exclude UI rendering, polling, concurrent writers, remote databases and live integration. SQLite uses memory. The optional PostgreSQL check compares results and state, without making a speed comparison. No operational savings, production readiness or real-world effectiveness can be inferred.

## Interview explanation

“The referral ID tells the database which record to update. The patient ID can appear on several orders. Staff notes live separately, so a newer source correction leaves them intact. We tested that with repeated and invalid imports. For duplicate detection we compared pairs against a separate answer key. The date rule caught same-day copies but missed shifted ones, which is why the system asks a reviewer to decide.”

Jun Lee supplied the four-clinic workflow, operational problem and requirements. The AI assistant implemented and tested this independent simulation and wrote the evidence. See [development status](STATUS.md) for verification and the next milestone.
