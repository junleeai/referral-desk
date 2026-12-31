import csv
import json
import hashlib
from pathlib import Path
from statistics import mean, median, stdev
from time import perf_counter
from ehr_api import Feed, serve, create_app
from .design import CASES, ARMS, generate
from .arms import sheet, central
from .scoring import score, RATIOS
from .matching import evaluate

METRICS = [
    *RATIOS,
    "actions",
    "interventions",
    "quality_open",
    "followup_open",
    "false_alerts",
    "runtime_ms",
]


def save(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with path.open(newline="") as f:
        for a, b in zip(rows, csv.DictReader(f), strict=True):
            assert b == {k: str(v) if v is not None else "" for k, v in a.items()}


def describe(values):
    m = mean(values)
    sd = stdev(values)
    assert len(values) == 30
    half = 2.04523 * sd / len(values) ** 0.5
    return dict(
        n=len(values),
        mean=m,
        median=median(values),
        sd=sd,
        lower=m - half,
        upper=m + half,
    )


def summarize(rows):
    results = []
    for scenario in CASES:
        group = [r for r in rows if r["scenario"] == scenario]
        for metric in METRICS:
            series = {
                arm: {r["seed"]: r[metric] for r in group if r["workflow"] == arm}
                for arm in ARMS
            }
            for arm, x in series.items():
                if any(v is None for v in x.values()):
                    continue
                results.append(
                    dict(
                        scenario=scenario,
                        metric=metric,
                        workflow=arm,
                        contrast="level",
                        **describe(list(x.values())),
                        relative=None,
                    )
                )
                if arm != "Central":
                    other = series["Central"]
                    if None in other.values():
                        continue
                    delta = describe([other[i] - v for i, v in x.items()])
                    ref = mean(x.values())
                    results.append(
                        dict(
                            scenario=scenario,
                            metric=metric,
                            workflow=arm,
                            contrast="Central minus comparator",
                            **delta,
                            relative=delta["mean"] / ref if ref else None,
                        )
                    )
    return results


def run(out):
    records = []
    clinics = []
    feed = Feed()
    inputs = out / "inputs"
    inputs.mkdir()
    with serve(create_app(feed)) as port:
        for seed in range(5100, 5130):
            for name, case in CASES.items():
                batch, key = generate(seed, case.n)
                payload = json.dumps(batch).encode()
                token = hashlib.sha256(payload).hexdigest()
                folder = inputs / f"{seed}-{case.n}"
                if not folder.exists():
                    folder.mkdir()
                    (folder / "inbox.json").write_bytes(payload)
                    (folder / "answer.json").write_text(
                        json.dumps(
                            [key.latest, key.deadlines, sorted(key.pairs), key.future]
                        )
                    )
                for arm in ARMS:
                    t = perf_counter()
                    state = (
                        central(batch, case, seed, feed, port)
                        if arm == "Central"
                        else sheet(batch, case, seed, arm == "Basic")
                    )
                    elapsed = (perf_counter() - t) * 1000
                    assert json.dumps(batch).encode() == payload
                    info = dict(
                        scenario=name, seed=seed, workflow=arm, input_sha256=token
                    )
                    data, groups = score(batch, key, state, case)
                    records.append({**info, **data, "runtime_ms": elapsed})
                    clinics.extend({**info, **r} for r in groups)
                    if seed == 5100 and name == "Moderate" and arm != "Central":
                        save(
                            out / (arm + ".csv"),
                            [
                                dict(
                                    **r._asdict(),
                                    next_contact=state.next.get(r.ref),
                                    due=r.ref in state.alerts,
                                )
                                for r in state.rows.values()
                            ],
                        )
                    if seed == 5100 and name == "Reference" and arm == "Enhanced":
                        (out / "example.json").write_text(
                            json.dumps(
                                [
                                    list(r) + [state.next.get(r.ref)]
                                    for r in state.rows.values()
                                ]
                            )
                        )
            print(seed, flush=True)
    save(out / "runs.csv", records)
    save(out / "clinics.csv", clinics)
    save(out / "summary.csv", summarize(records))
    save(out / "pairs.csv", evaluate())


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
