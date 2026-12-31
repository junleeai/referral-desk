"""Only the scorer joins outputs to adjudications."""

from datetime import date
from .design import FIRST, AS_OF


def ratio(n, d):
    return n / d if d else None


def score(batch, key, state, case):
    gold = key.latest
    inspected = set(
        sorted(state.alerts, key=lambda k: (state.alerts[k], k))[: case.capacity]
    )
    due = {
        k
        for k, r in gold.items()
        if r.status == "Pending"
        and (
            date.fromisoformat(key.deadlines[k]) <= AS_OF
            if k in key.deadlines
            else (AS_OF - date.fromisoformat(r.created)).days >= 7
        )
    }
    issues = {
        (k, i)
        for k, r in gold.items()
        for i, yes in enumerate((r.patient is None, r.code is None, r.docs == "no"))
        if yes
    }
    journal = {(r.ref, r.stamp) for r in batch.intake + batch.changes}
    quality = {k for k, _ in state.missing} | {k for pair in state.pairs for k in pair}
    status = {k for k, r in state.rows.items() if r.status == gold[k].status}
    current = {k for k, r in state.rows.items() if r.stamp == gold[k].stamp}
    exact = {
        k
        for k, r in state.rows.items()
        if r == gold[k] and state.next.get(k) == key.deadlines.get(k)
    }
    exact_version = {k for k, r in state.rows.items() if r == gold[k]}
    lag = sum(
        (state.visible[k] if k in exact_version else 32)
        - (0 if r.stamp == FIRST else 26)
        for k, r in gold.items()
    )
    reviewed = min(case.capacity, len(quality))
    opportunities = len(batch.edits) if case.race else 0
    hit = len(state.pairs & key.pairs)
    identified = set(state.alerts)
    raw = dict(
        records=len(gold),
        correct=len(status),
        stale=len(gold) - len(current),
        matched=len(exact),
        due=len(due),
        missed=len(due - identified),
        uninspected=len(due - inspected),
        false_alerts=len(identified - due),
        missing_fields=len(issues),
        found=len(issues & state.missing),
        odd_codes=sum(r.code == "ODD" for r in gold.values()),
        contests=opportunities,
        overwrites=state.conflicts,
        blocked=state.blocked,
        logged=len(journal & state.audit),
        versions=len(journal),
        lag_hours=lag,
        candidates=len(state.pairs),
        true_pairs=len(key.pairs),
        hits=hit,
        interventions=state.repairs + state.blocked,
        reviewed=reviewed,
        quality_open=len(quality) - reviewed,
        followup_open=len(identified) - len(inspected),
        assigned=len(batch.edits) * (1 + int(case.race)),
        actions=state.tasks + state.repairs + len(inspected) + reviewed,
    )
    rates = {k: ratio(raw[a], raw[b]) for k, (a, b) in RATIOS.items()}
    clinics = []
    for clinic in sorted({r.clinic for r in gold.values()}):
        ids = {k for k, r in gold.items() if r.clinic == clinic}
        clinics.append(
            dict(
                clinic=clinic,
                records=len(ids),
                correct=len(ids & status),
                due=len(ids & due),
                missed=len((ids & due) - identified),
                uninspected=len((ids & due) - inspected),
            )
        )
    return {**raw, **rates}, clinics


RATIOS = dict(
    status_rate=("correct", "records"),
    stale_rate=("stale", "records"),
    reconciliation=("matched", "records"),
    miss_rate=("missed", "due"),
    uninspected_rate=("uninspected", "due"),
    missing_recall=("found", "missing_fields"),
    conflict_rate=("overwrites", "contests"),
    audit=("logged", "versions"),
    delay=("lag_hours", "records"),
    precision=("hits", "candidates"),
    recall=("hits", "true_pairs"),
)
