"""Generate a prospective workload and a separate adjudication file."""

from dataclasses import dataclass
from datetime import timedelta
from random import Random
from itertools import combinations
from collections import defaultdict
from typing import NamedTuple
from pipeline import AS_OF, CLINICS
from operations import STATUSES


class Row(NamedTuple):
    ref: str
    patient: str | None
    clinic: str
    specialty: str
    code: str | None
    created: str
    status: str
    docs: str
    stamp: str


@dataclass(frozen=True)
class Condition:
    p: float = 0.05
    n: int = 240
    capacity: int = 60
    delayed: bool = False
    race: bool = False
    outage: bool = False
    skip: bool = True
    typo: bool = True


CASES = dict(
    NoSkip=Condition(skip=False),
    NoTypo=Condition(typo=False),
    Reference=Condition(0),
    Low=Condition(0.01),
    Moderate=Condition(),
    High=Condition(0.15),
    Volume=Condition(n=480),
    Delayed=Condition(delayed=True),
    Concurrent=Condition(race=True),
    Outage=Condition(outage=True),
    Limited=Condition(capacity=15),
    Offline=Condition(0, outage=True),
)
ARMS = ("Basic", "Enhanced", "Central")
TODAY = str(AS_OF)
LATER = str(AS_OF + timedelta(days=2))
FIRST = "2026-10-10T00:00:00Z"
SECOND = "2026-10-11T02:00:00Z"
SPECIALTIES = ("Cardiology", "Dermatology", "Neurology", "Orthopedics")
CODES = ("S01", "S02", "S03", "S04")


def population(seed, n):
    rng = Random(seed)
    ids = rng.sample(range(100000, 1000000), n)
    patients = rng.sample(range(100000, 1000000), n)
    data = []
    labels = set()

    def clinic():
        return rng.choices(CLINICS, [36, 28, 22, 14])[0]

    for i in range(n - n // 10):
        c, s, k = clinic(), rng.choice(SPECIALTIES), rng.choice(CODES)
        day = AS_OF - timedelta(days=rng.randint(4, 24))
        patient = f"P{seed}-{patients.pop()}"

        def add():
            r = Row(
                f"R{ids.pop()}",
                patient if rng.random() >= 0.03 else None,
                c,
                s,
                None if rng.random() < 0.06 else ("ODD" if rng.random() < 0.05 else k),
                str(day),
                rng.choices(STATUSES, [55, 25, 15, 5])[0],
                "no"
                if rng.random() < (0.06, 0.10, 0.15, 0.21)[CLINICS.index(c)]
                else "yes",
                FIRST,
            )
            data.append(r)
            return r.ref

        a = add()
        if i < n // 10:
            repeat = i % 2 == 0
            day -= timedelta(
                days=rng.choices(
                    [0, 1, 2, 3, 5, 7],
                    [40, 20, 15, 12, 8, 5] if repeat else [20, 15, 15, 15, 15, 20],
                )[0]
            )
            if rng.random() < (0.12 if repeat else 0.45):
                c = clinic()
            if rng.random() < (0.10 if repeat else 0.45):
                s = rng.choice(SPECIALTIES)
            if rng.random() < (0.20 if repeat else 0.60):
                k = rng.choice(CODES)
            b = add()
            if repeat:
                labels.add(tuple(sorted((a, b))))
    rng.shuffle(data)
    return tuple(data), frozenset(labels)


class Batch(NamedTuple):
    intake: tuple
    edits: tuple
    changes: tuple
    late: tuple


class Key(NamedTuple):
    latest: dict
    deadlines: dict
    pairs: frozenset
    future: Row


def generate(seed, n):
    rows, pairs = population(seed, n)
    rng = Random(seed + 30000)
    staff = [r.ref for r in rows if r.status == "Pending" and r.patient][: n // 20]
    edits = tuple((ref, TODAY if i % 2 else LATER) for i, ref in enumerate(staff))
    eligible = [r for r in rows if r.ref not in staff and r.status in STATUSES[:2]][
        : n // 4
    ]
    latest = {r.ref: r for r in rows}
    updates = []
    for r in eligible:
        status = (
            "Pending"
            if r.status == "Scheduled"
            else ("Cancelled" if rng.random() < 0.4 else "Scheduled")
        )
        latest[r.ref] = r._replace(status=status, stamp=SECOND)
        updates.append(latest[r.ref])
    late = tuple(updates[4::5] + eligible[3::4])
    future = rows[0]._replace(stamp="2026-10-12T01:00:00Z", status="Completed")
    return Batch(rows, edits, tuple(updates), late), Key(
        latest, dict(edits), pairs, future
    )


def candidates(rows):
    groups = defaultdict(list)
    for r in rows:
        if r.patient:
            groups[r.patient].append(r)
    for group in groups.values():
        for a, b in combinations(group, 2):
            yield tuple(sorted((a.ref, b.ref))), a, b
