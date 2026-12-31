"""Create fictional referrals and an independent answer key for the initial snapshot."""
import argparse
import csv
from datetime import timedelta
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter

from benchmark_files import INPUTS, hashes, json_text, run_folder
from pipeline import AS_OF, CLINICS, FIELDS

SPECIALTIES = {"Cardiology": "I10", "Neurology": "G43.909",
               "Dermatology": "L30.9", "Orthopedics": "M25.561"}
# Sampling weights, maximum age in days, probability of missing documents.
PROFILES = {
    "Clinic_A": (36, 20, .06), "Clinic_B": (28, 35, .10),
    "Clinic_C": (22, 50, .15), "Clinic_D": (14, 65, .21),
}
CONFIG = {
    "snapshot": AS_OF.isoformat(), "profiles_weight_max_age_missing_docs": PROFILES,
    "status_weights": {"Pending": 45, "Scheduled": 25, "Completed": 25, "Cancelled": 5},
    "missing_patient": .015, "missing_code": .05,
    "duplicate_pairs_per_1000": 12, "shift_probability": .30,
    "lookalike_pairs_per_1000": 3, "different_specialty_pairs_per_1000": 8,
    "specialties": SPECIALTIES,
}


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(rows, seed, folder):
    rng = Random(seed)
    ids = [f"REF{i:06d}" for i in range(1, rows + 1)]
    rng.shuffle(ids)
    records = []
    missing = {"patient_id": [], "code": [], "documents": []}
    pairs = {"same_day": [], "shifted": [], "lookalike": [], "different_specialty": []}
    weights = [PROFILES[c][0] for c in CLINICS]
    statuses = CONFIG["status_weights"]

    def add(patient, clinic, specialty, age, *, pending=False, forced=None):
        ref = ids.pop()
        day = (AS_OF - timedelta(days=age)).isoformat()
        # Assign truth before rendering the fields. Paired IDs must remain visible.
        if forced is None:
            forced = []
            if patient is None and rng.random() < CONFIG["missing_patient"]:
                forced.append("patient_id")
            if rng.random() < CONFIG["missing_code"]:
                forced.append("code")
            if rng.random() < PROFILES[clinic][2]:
                forced.append("documents")
        for issue in forced:
            missing[issue].append(ref)
        status = "Pending" if pending else rng.choices(list(statuses), list(statuses.values()))[0]
        stamp = f"{day}T{rng.randrange(8, 18):02}:{rng.randrange(60):02}:00Z"
        record = dict(referral_id=ref, patient_id="" if "patient_id" in forced else patient or "P"+ref[3:],
                      clinic_id=clinic, specialty=specialty,
                      diagnosis_code="" if "code" in forced else SPECIALTIES[specialty],
                      created_date=day, status=status,
                      documents_complete="no" if "documents" in forced else "yes",
                      updated_at_utc=stamp)
        records.append(record)
        return record

    # Fixed sentinels keep even the smallest fixture meaningful.
    below = add(None, "Clinic_A", "Cardiology", 6, pending=True, forced=[])
    on = add(None, "Clinic_B", "Neurology", 7, pending=True, forced=[])
    target = add(None, "Clinic_C", "Dermatology", 8, pending=True, forced=["documents"])
    add(None, "Clinic_D", "Orthopedics", 9, pending=True, forced=list(missing))
    boundary = {r["referral_id"]: age for r, age in zip((below, on, target), (6, 7, 8))}

    def profile():
        clinic = rng.choices(CLINICS, weights)[0]
        return clinic, rng.choice(list(SPECIALTIES)), rng.randint(0, PROFILES[clinic][1])

    # The scenario, not the SQL key, decides which two orders represent one intent.
    scenarios = ["same_day", "shifted"]
    for _ in range(2, rows * CONFIG["duplicate_pairs_per_1000"] // 1000):
        scenarios.append("shifted" if rng.random() < CONFIG["shift_probability"] else "same_day")
    for kind in ("lookalike", "different_specialty"):
        scenarios.extend([kind] * max(1, rows * CONFIG[kind + "_pairs_per_1000"] // 1000))
    for i, kind in enumerate(scenarios):
        patient = f"P9{i:07d}"
        clinic, specialty, age = profile()
        a = add(patient, clinic, specialty, age)
        if kind == "different_specialty":
            specialty = rng.choice([s for s in SPECIALTIES if s != specialty])
        if kind == "shifted":
            age += rng.randint(1, 3)
        b = add(patient, clinic, specialty, age)
        pairs[kind].append(sorted((a["referral_id"], b["referral_id"])))
    while ids:
        add(None, *profile())
    rng.shuffle(records)
    write_csv(folder / "initial.csv", records)
    truth = {"missing": missing, "pairs": pairs, "boundary_age_days": boundary}
    (folder / "truth.json").write_text(json_text(truth), encoding="utf-8", newline="")

    correction = dict(target, documents_complete="yes", updated_at_utc=f"{AS_OF}T19:00:00Z")
    new = dict(below, referral_id=f"REF{rows+1:06d}", patient_id="PNEW",
               created_date=str(AS_OF), updated_at_utc=f"{AS_OF}T19:05:00Z")
    stale = dict(on, status="Cancelled", updated_at_utc=on["created_date"]+"T01:00:00Z")
    write_csv(folder / "updates.csv", [new, correction, below, stale])
    write_csv(folder / "malformed.csv", [
        dict(new, referral_id=f"REF{rows+2:06d}"), dict(new, clinic_id="Invalid")])

    expected = {
        "initial": dict(inserted=rows, updated=0, unchanged=0, stale=0),
        "initial_replay": dict(inserted=0, updated=0, unchanged=rows, stale=0),
        "updates": dict(inserted=1, updated=1, unchanged=1, stale=1),
        "updates_replay": dict(inserted=0, updated=0, unchanged=3, stale=1),
        "final_rows": rows+1, "final_versions": rows+2, "staff_actions": 1,
    }
    manifest = {
        "format": 1, "seed": seed, "rows": rows, "config": CONFIG, "sha256": hashes(folder),
        "denominators": {"rows": rows, "unordered_pairs": rows*(rows-1)//2,
                         "pairs_by_scenario": {k: len(v) for k, v in pairs.items()},
                         "missing_by_rule": {k: len(v) for k, v in missing.items()}},
        "expected": expected,
        "action": dict(referral_id=target["referral_id"], actor="Staff_C",
                       note="Requested missing document", next_contact=str(AS_OF+timedelta(days=3))),
    }
    (folder / "manifest.json").write_text(json_text(manifest), encoding="utf-8", newline="")


def generate(rows, seed, out):
    if rows < 12:
        raise ValueError("At least 12 rows are required for the controlled scenarios")
    folder = run_folder(out)
    folder.mkdir(parents=True, exist_ok=True)
    # Stage below the requested path. Identical reruns are safe, edits are preserved.
    with TemporaryDirectory(dir=folder) as temp:
        stage = Path(temp)
        build(rows, seed, stage)
        names = (*INPUTS, "manifest.json")
        for name in names:
            dest = folder / name
            if dest.exists() and dest.read_bytes() != (stage / name).read_bytes():
                raise FileExistsError(f"{dest} differs. Choose a new run directory")
        for name in names:
            if not (folder / name).exists():
                (stage / name).rename(folder / name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rows", type=int, default=50000)
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    start = perf_counter()
    try:
        generate(args.rows, args.seed, args.out)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(f"Generated {args.rows:,} referrals in {perf_counter()-start:.3f}s under {args.out}")
