from datetime import date
from statistics import mean
from time import perf_counter
from .design import candidates, population
from .scoring import ratio


def predict(rows, rule):
    selected = set()
    for pair, a, b in candidates(rows):
        days = abs((date.fromisoformat(a.created) - date.fromisoformat(b.created)).days)
        clinic = a.clinic == b.clinic
        specialty = a.specialty == b.specialty
        if rule.startswith("W"):
            use = clinic and specialty and days <= int(rule[1:])
        else:
            points = 2 * (clinic + specialty + int(bool(a.code) and a.code == b.code))
            points += 3 if not days else 2 if days <= 3 else 1 if days <= 7 else 0
            use = points >= int(rule[1:])
        if use:
            selected.add(pair)
    return selected


def evaluate():
    winner = None
    out = []
    seen = set()
    for split, start, n in [("development", 6100, 10), ("test", 7100, 30)]:
        rules = (
            ["S" + str(i) for i in range(5, 10)]
            if split == "development"
            else ["W0", "W1", "W3", "W7", winner]
        )
        for seed in range(start, start + n):
            rows, key = population(seed, 1200)
            ids = {r.patient for r in rows if r.patient}
            assert not seen & ids
            seen.update(ids)
            possible = {pair for pair, _, _ in candidates(rows)}
            for rule in rules:
                t = perf_counter()
                pred = predict(rows, rule)
                ms = 1000 * (perf_counter() - t)
                tp = len(pred & key)
                out.append(
                    dict(
                        split=split,
                        seed=seed,
                        rule=rule,
                        tp=tp,
                        fp=len(pred - key),
                        fn=len(key - pred),
                        reviews=len(pred),
                        precision=ratio(tp, len(pred)),
                        recall=tp / len(key),
                        f1=2 * tp / (len(pred) + len(key)),
                        unreachable=len(key - possible),
                        runtime_ms=ms,
                    )
                )
        if split == "development":

            def objective(rule):
                group = [r for r in out if r["rule"] == rule]
                return (
                    mean(r["f1"] for r in group),
                    -mean(r["reviews"] for r in group),
                    rule,
                )

            winner = max(rules, key=objective)
    return out
