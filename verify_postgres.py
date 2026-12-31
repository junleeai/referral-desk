"""Optional Unix parity check with local PostgreSQL binaries and a private socket."""
import argparse
from contextlib import closing, contextmanager
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluate import evaluate, exercise, load_inputs
from generate import generate
from pipeline import AS_OF, connect


def compare(folder):
    generate(50000, 42, folder)
    baseline = evaluate(folder)
    manifest, truth = load_inputs(folder)
    with closing(connect()) as db:
        version = db.execute("SHOW server_version").fetchone()[0]
        metrics, results = exercise(db, folder, manifest, truth, AS_OF, {})
    if metrics != baseline["initial"] or results != baseline["sync"]:
        raise AssertionError("PostgreSQL and SQLite results differ")
    print(f"PASS · PostgreSQL {version} matched SQLite on 50,000 rows, all metrics and sync checks")


@contextmanager
def disposable_postgres(binaries):
    # Ignore all existing connection settings, including libpq service definitions.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PG") and k not in ("DATABASE_URL", "TEST_POSTGRES")}
    with TemporaryDirectory(dir="/tmp") as temp, patch.dict(os.environ, env, clear=True):
        base = Path(temp)
        cluster = base / "cluster"
        subprocess.run([binaries / "initdb", "-D", cluster, "-U", "bench", "--encoding=UTF8",
                        "--locale=C", "--auth-local=trust", "--auth-host=reject"],
                       stdout=subprocess.DEVNULL, check=True)
        control = [binaries / "pg_ctl", "-D", cluster, "-w"]
        subprocess.run([*control, "-l", base / "log", "-o",
                        f"-c listen_addresses='' -k {temp}", "start"], check=True)
        try:
            os.environ["DATABASE_URL"] = f"host={temp} user=bench dbname=postgres"
            yield base
        finally:
            subprocess.run([*control, "-m", "fast", "stop"], check=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--bin", type=Path, required=True, help="Directory containing initdb and pg_ctl")
    binaries = cli.parse_args().bin.resolve()
    with disposable_postgres(binaries) as base:
        compare(base / "run")


if __name__ == "__main__":
    main()
