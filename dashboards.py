"""Read-only, versioned analytical inputs, independent of worklist writes."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import mean, stdev

import pandas as pd

DATA = Path(__file__).resolve().parent / "generated" / "dashboards"
DIGESTS = {
    "ReferralSnapshot.csv": "e6b5da316c5c2f39317effb80449dfc4af36ba6be8860f9a01b71a47cb078807",
    "WorkflowRuns.csv": "2c1aa63265798d2fa989a7ad8a36a079ba17961831d5161e605f60f9d2eba0a3",
    "PairTrials.csv": "4beb87abc1dd3d2d222afb2fbe3ba033aa9d47330e307e6f3494d62f769d033e",
}


def check_bytes(name, raw):
    if sha256(raw).hexdigest() != DIGESTS[name]:
        raise ValueError(f"{name} does not match the approved synthetic release.")


VIEWS = {
    "Executive Overview": "space_dashboard",
    "Clinic Operations": "domain",
    "Workflow Evaluation": "science",
}
ARMS = ["Basic Excel", "Enhanced Excel", "ReferralDesk"]
RATES = {
    "Accuracy": ("Correct Status", "Batch Size"),
    "Missed": ("Missed Due", "True Due"),
    "Reconciliation": ("Matched Records", "Batch Size"),
    "Uninspected": ("Uninspected Due", "True Due"),
}
SCENARIOS = {
    "Moderate": "5% manual error probability per eligible opportunity",
    "Reference": "No injected manual errors",
    "Low": "1% manual error probability",
    "High": "15% manual error probability",
    "Volume": "Twice the referrals with unchanged staffing",
    "Delayed": "Half of eligible requests delayed in expectation",
    "Concurrent": "Competing deadline changes",
    "Outage": "Central update unavailable, manual source available",
    "Offline": "Central update unavailable, no manual errors",
    "Limited": "Only 15 inspection slots per queue",
    "NoSkip": "Exploratory · no transfer omissions",
    "NoTypo": "Exploratory · no status transcription errors",
}


def load(name, folder=DATA):
    raw = (folder / name).read_bytes()
    check_bytes(name, raw)
    return pd.read_csv(
        BytesIO(raw),
        keep_default_na=name == "WorkflowRuns.csv",
        float_precision="round_trip",
    )


def export(frame):
    return frame.to_csv(index=False).encode("utf-8-sig")


def cohort(frame, clinics, specialties, dates):
    if len(dates) != 2:
        return frame.iloc[:0]
    mask = frame["Created Date"].between(str(dates[0]), str(dates[1]))
    for field, items in [("Clinic", clinics), ("Specialty", specialties)]:
        if items:
            mask &= frame[field].isin(items)
    return frame.loc[mask]


def metrics(frame):
    n = len(frame)
    pending = frame[frame["Pending Flag"] == 1]
    p = len(pending)
    late, today, quality, duplicates, missing = [
        int(frame[k].sum())
        for k in (
            "Overdue Flag",
            "Today Flag",
            "Quality Flag",
            "Duplicate Flag",
            "Missing Docs",
        )
    ]
    return dict(
        total=n,
        pending=p,
        late=late,
        today=today,
        quality=quality,
        duplicates=duplicates,
        missing=missing,
        pending_rate=p / n if n else None,
        late_rate=late / p if p else None,
        quality_rate=quality / n if n else None,
        due=late + today,
        due_rate=(late + today) / p if p else None,
        docs=(n - missing) / n if n else None,
        avg=pending["Age Days"].mean() if p else None,
        old=int((pending["Age Days"] >= 30).sum()),
        no_id=int(pending["Missing ID"].sum()),
        no_docs=int(pending["Missing Docs"].sum()),
    )


def distribution(frame, field):
    order = (
        ["Pending", "Scheduled", "Completed", "Cancelled"]
        if field == "Status"
        else ["0–6", "7–13", "14–29", "30+"]
    )
    return frame[field].value_counts().reindex(order, fill_value=0)


def interval(values):
    if len(values) != 30 or values.isna().any():
        return None
    estimate = 100 * mean(values)
    margin = 100 * 2.04523 * stdev(values) / 30**0.5
    return estimate, estimate - margin, estimate + margin


def experiment(frame):
    keys = frame.groupby(["Scenario", "Workflow"])
    if frame.duplicated(["Scenario", "Workflow", "Seed"]).any() or not all(
        set(g.Seed) == set(range(5100, 5130)) for _, g in keys
    ):
        raise ValueError("Incomplete paired sample")
    rates = frame.assign(**{k: frame[a] / frame[b] for k, (a, b) in RATES.items()})
    return rates.groupby(["Scenario", "Workflow"])[list(RATES)].mean()


def gaps(sample):
    central = sample[sample.Workflow == "ReferralDesk"]
    if (
        sample.Scenario.nunique() != 1
        or len(central) != 30
        or central.Seed.nunique() != 30
    ):
        return {}
    return {
        k: interval(central[k + " Gap"])
        for k in ["Status", "Miss", "Reconciliation", "Inspection"]
    }


def pair_results(pairs):
    rates = pairs.assign(
        precision=pairs.tp / pairs.reviews,
        recall=pairs.tp / (pairs.tp + pairs.fn),
        f1=2 * pairs.tp / (2 * pairs.tp + pairs.fp + pairs.fn),
    )
    by = rates.groupby("rule")
    result = (
        by[["precision", "recall", "f1", "reviews"]]
        .mean()
        .join(by[["tp", "fp", "fn"]].sum())
    )
    scores = rates.pivot(index="seed", columns="rule", values="f1")
    return result.loc[["W0", "W1", "W3", "W7", "S6"]], interval(scores.S6 - scores.W7)
