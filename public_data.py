"""Fixed release only. No path, URL, database or credentials come from a visitor."""

from pathlib import Path
import gzip
from io import BytesIO

import pandas as pd
import streamlit as st
from dashboards import DIGESTS, check_bytes

BUNDLE = Path(__file__).resolve().parent / "demo_data"


def release_bytes(name):
    if name not in DIGESTS:
        raise ValueError("Unknown dataset")
    path = BUNDLE / (name + ".gz")
    if BUNDLE.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("Invalid bundle")
    with gzip.open(path, "rb") as stream:
        raw = stream.read(5_000_001)
    check_bytes(name, raw)
    return raw


def load_release(name):
    return pd.read_csv(
        BytesIO(release_bytes(name)),
        keep_default_na=name == "WorkflowRuns.csv",
        float_precision="round_trip",
    )


read_release = st.cache_data(show_spinner=False, scope="session", max_entries=3)(
    load_release
)
