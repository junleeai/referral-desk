"""Read-only public entry point. The staff application is deliberately separate."""

from pathlib import Path
import zlib
import streamlit as st

import dashboard_ui as ui
from dashboards import VIEWS
from public_data import read_release

ROOT = Path(__file__).resolve().parent
EXPLORE = "Explore referrals"


def explore():
    st.html(ROOT / "dashboard.css")
    st.title(EXPLORE, anchor=False)
    st.caption(
        "Synthetic records only · 11 October 2026 · no patient identifiers or notes"
    )
    frame = read_release("ReferralSnapshot.csv")
    clinic, status, flag = st.columns(3)

    def first_page():
        st.session_state.demo_page = 1

    options = ["All clinics", *sorted(frame.Clinic.unique())]
    c = clinic.selectbox(
        "Clinic", options, filter_mode=None, key="demo_clinic", on_change=first_page
    )
    states = ["All statuses", *sorted(frame.Status.unique())]
    s = status.selectbox(
        "Status", states, filter_mode=None, key="demo_status", on_change=first_page
    )
    quality = flag.checkbox(
        "Quality flags only", key="demo_quality", on_change=first_page
    )
    if c != options[0]:
        frame = frame[frame.Clinic == c]
    if s != states[0]:
        frame = frame[frame.Status == s]
    if quality:
        frame = frame[frame["Quality Flag"] == 1]

    def reset():
        st.session_state.update(
            demo_clinic=options[0], demo_status=states[0], demo_quality=False, demo_page=1
        )

    st.button("Reset filters", on_click=reset)
    if frame.empty:
        st.info("No matching synthetic referrals.")
        return
    pages = (len(frame) + 24) // 25
    page = (
        st.select_slider("Page", options=list(range(1, pages + 1)), key="demo_page")
        if pages > 1
        else 1
    )
    start = 25 * (page - 1)
    st.caption(
        f"{len(frame):,} referrals · showing {start + 1:,}–{min(start + 25, len(frame)):,}"
    )
    columns = [
        "Referral ID",
        "Clinic",
        "Specialty",
        "Status",
        "Age Days",
        "Due Date",
        "Quality Flag",
    ]
    ui.table(
        "|".join(columns),
        frame.iloc[start : start + 25][columns].itertuples(index=False, name=None),
    )
    ui.download(frame, "synthetic-referrals.csv")


def main():
    st.set_page_config(page_title="ReferralDesk · Synthetic demo", layout="wide")
    st.html(ROOT / "desk.css")
    with st.sidebar:
        st.html(
            '<div class="brand"><div class="mark"></div>ReferralDesk</div><div class="kicker">Analytics</div>'
        )
        options = {**VIEWS, EXPLORE: "table_rows"}
        active = st.session_state.setdefault("public_view", next(iter(VIEWS)))
        for view, icon in options.items():
            st.button(
                view,
                icon=f":material/{icon}:",
                width="stretch",
                key="nav_" + icon,
                type="primary" if active == view else "secondary",
                on_click=st.session_state.update,
                kwargs={"public_view": view},
            )
        st.divider()
        st.html('<span class="sample">Read-only demo</span>')
        st.caption("Synthetic data only. No live clinical system. No staff actions.")
    try:
        if active == EXPLORE:
            explore()
        elif active in VIEWS:
            ui.show(active, loader=read_release)
    except (OSError, ValueError, EOFError, zlib.error):
        st.error(
            "The verified synthetic release is unavailable. No alternative data was loaded."
        )


main()
