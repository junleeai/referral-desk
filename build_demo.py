"""Pack only the three approved synthetic releases. Never invoked by the demo."""

from pathlib import Path
import gzip

from dashboards import DATA, DIGESTS, check_bytes


def build():
    output = Path(__file__).parent / "demo_data"
    inputs = {name: (DATA / name).read_bytes() for name in DIGESTS}
    for name, raw in inputs.items():
        check_bytes(name, raw)
    output.mkdir(exist_ok=True)
    for name, raw in inputs.items():
        (output / (name + ".gz")).write_bytes(gzip.compress(raw, mtime=0))


if __name__ == "__main__":
    build()
