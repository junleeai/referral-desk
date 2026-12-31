"""Streamlit analytics views. All widget state lives outside the staff workflow."""

from datetime import date
from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import dashboards as d

NAVY, TEAL, RED, AMBER = "#102f49", "#006e68", "#ac352b", "#995000"
CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
S = st.session_state
FILTERS = ("rd_clinics", "rd_specialties", "rd_dates")


@st.cache_data(show_spinner=False)
def cached(name, stamp):
    return d.load(name)


def source(name):
    stat = (d.DATA / name).stat()
    return cached(name, (stat.st_mtime_ns, stat.st_size, stat.st_ino))


def reset(bounds):
    # Explicit values also clear the browser's persisted session widgets.
    S.update(rd_clinics=[], rd_specialties=[], rd_dates=bounds)


def pick_clinic(key):
    points = S[key].selection.points
    if points and points[-1].get("y") in (
        "Clinic A",
        "Clinic B",
        "Clinic C",
        "Clinic D",
    ):
        S.rd_clinics = [points[-1]["y"]]


def percentage(x):
    return "—" if x is None else f"{x:.2%}"


def cards(items):
    body = "".join(
        f'<div class="rd-card" style="--tone:{color}"><span>{title}</span><b>{value}</b><small>{detail}</small></div>'
        for title, value, detail, color in items
    )
    st.html(f'<div class="rd-cards" style="--n:{len(items)}">{body}</div>')


def caption(text):
    st.html(f'<div class="rd-guide">{escape(text)}</div>')


def title(name, hint):
    st.html(f'<div class="rd-title"><h2>{name}</h2><small>{hint}</small></div>')


def note(text, warning=False):
    st.html(f'<div class="rd-note {"warn" if warning else ""}">{text}</div>')


def meter(rate, color):
    if rate is None:
        return "—"
    return f'<span class="rd-meter"><i aria-hidden="true"><span style="width:{rate:.5%};--tone:{color}"></span></i><b>{percentage(rate)}</b></span>'


def table(headers, rows):
    cols = headers.split("|")
    top = "".join(f'<th scope="col">{h}</th>' for h in cols)
    body = "".join(
        "<tr>"
        + "".join(
            f'<td data-key="{escape(h)}">{v}</td>'
            for h, v in zip(cols, row, strict=True)
        )
        + "</tr>"
        for row in rows
    )
    st.html(
        f'<table class="rd-table"><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table>'
    )


def chart(fig, height=200, select=False):
    fig.update_layout(
        height=height,
        margin=dict(
            t=fig.layout.margin.t or 10,
            l=fig.layout.margin.l or 3,
            r=fig.layout.margin.r or 72,
            b=4,
        ),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Arial", size=13, color=NAVY),
        hoverlabel=dict(bgcolor=NAVY, font_color="white"),
        bargap=0.42,
        uniformtext_minsize=12,
        uniformtext_mode="show",
        dragmode=False,
    )
    fig.update_xaxes(fixedrange=True, automargin=True, zeroline=False, showgrid=False)
    fig.update_yaxes(fixedrange=True, automargin=True, zeroline=False, showgrid=False)
    if select:
        key = "rd_age_" + str(S.get("rd_clinics", []))
        st.plotly_chart(
            fig,
            key=key,
            theme=None,
            config=CONFIG,
            on_select=lambda: pick_clinic(key),
            selection_mode="points",
        )
    else:
        st.plotly_chart(fig, theme=None, config=CONFIG)


def bars(labels, values, text, hover, color, limit=None, vertical=False, select=False):
    maximum = max(values) or 1
    # Reserve a separate label gutter so even the longest bar retains its exact value.
    axis = dict(range=[0, limit or maximum], showticklabels=False)
    fig = go.Figure(
        go.Bar(
            x=labels if vertical else values,
            y=values if vertical else labels,
            orientation="v" if vertical else "h",
            marker_color=color,
            text=text,
            textposition="outside",
            textangle=0,
            textfont=dict(size=13, color=NAVY),
            cliponaxis=False,
            customdata=hover,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    if vertical:
        fig.update_yaxes(**axis)
        fig.update_layout(margin_t=50, margin_r=12, margin_l=12)
    else:
        fig.update_layout(margin_r=132 if any("·" in v for v in text) else 72)
        fig.update_xaxes(**axis)
        fig.update_yaxes(autorange="reversed", ticklabelstandoff=6)
    chart(fig, select=select)


def download(df, name):
    st.download_button(
        "Download CSV",
        d.export(df),
        file_name=name,
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )


def controls(all_rows):
    bounds = tuple(
        date.fromisoformat(x)
        for x in (all_rows["Created Date"].min(), all_rows["Created Date"].max())
    )
    left, mid, right, button = st.columns(
        [1, 1, 1.3, 0.73], vertical_alignment="bottom"
    )
    clinics = left.multiselect(
        "Clinic",
        sorted(all_rows.Clinic.unique()),
        key=FILTERS[0],
        filter_mode=None,
        persist_state="session",
        placeholder="All clinics",
    )
    specialties = mid.multiselect(
        "Specialty",
        sorted(all_rows.Specialty.unique()),
        key=FILTERS[1],
        filter_mode=None,
        persist_state="session",
        placeholder="All specialties",
    )
    dates = right.date_input(
        "Created between",
        bounds,
        min_value=bounds[0],
        max_value=bounds[1],
        key=FILTERS[2],
        persist_state="session",
    )
    button.button("Reset filters", on_click=reset, args=(bounds,), width="stretch", key="rd_reset")
    return d.cohort(all_rows, clinics, specialties, dates)


def executive(rows, m, groups):
    if m["pending"]:
        note(
            f"<b>{m['due']:,} of {m['pending']:,} pending referrals ({percentage(m['due_rate'])})</b> are due or overdue on 11 October 2026."
        )
    else:
        note("No pending referrals in this selection. Overdue share is unavailable.")
    cards(
        [
            ("Total referrals", f"{m['total']:,}", "All current statuses", NAVY),
            (
                "Pending",
                f"{m['pending']:,}",
                percentage(m["pending_rate"]) + " of referrals",
                TEAL,
            ),
            (
                "Overdue",
                f"{m['late']:,}",
                percentage(m["late_rate"]) + " of pending",
                RED,
            ),
            ("Due today", f"{m['today']:,}", "Excludes overdue", AMBER),
            (
                "Any quality flag",
                f"{m['quality']:,}",
                percentage(m["quality_rate"]) + " of referrals",
                NAVY,
            ),
        ]
    )
    for col, field, heading, detail in zip(
        st.columns(2),
        ["Status", "Age Band"],
        ["Current status", "Age since referral creation"],
        [
            "Count and share of the selected referrals",
            "Calendar days · includes completed and cancelled referrals",
        ],
    ):
        with col, st.container(key="panel_" + field.replace(" ", "")):
            title(heading, detail)
            counts = d.distribution(rows, field)
            vertical = field == "Age Band"
            labels = [
                f"{n:,}<br>{n / len(rows):.2%}"
                if vertical
                else f"{n:,} · {n / len(rows):.2%}"
                for n in counts
            ]
            bars(
                counts.index.tolist(),
                counts.tolist(),
                labels,
                [f"{k} · {n:,} of {len(rows):,}" for k, n in counts.items()],
                NAVY if vertical else TEAL,
                vertical=vertical,
            )
    with st.container(key="panel_overview"):
        title(
            "Clinic overview",
            "Overdue share uses pending referrals. Each flagged referral counts once.",
        )
        table(
            "Clinic|Referrals|Pending|Overdue|Overdue share|Due today|Any quality flag",
            [
                [
                    k,
                    f"{x['total']:,}",
                    f"{x['pending']:,}",
                    f"{x['late']:,}",
                    meter(x["late_rate"], TEAL),
                    f"{x['today']:,}",
                    f"{x['quality']:,}",
                ]
                for k, x in groups.items()
            ],
        )


def operations(m, groups):
    active = {k: x for k, x in groups.items() if x["pending"]}
    if active:
        lead = max(active, key=lambda k: active[k]["late"])
        high = max(active, key=lambda k: active[k]["late_rate"])
        note(
            f"<b>{lead}</b> has {active[lead]['late']:,} overdue referrals. "
            + (
                f"The highest overdue share is <b>{high} at {percentage(active[high]['late_rate'])}</b>."
                if len(active) > 1
                else f"That is <b>{percentage(active[lead]['late_rate'])}</b> of its pending work."
            )
        )
    else:
        note("No pending work in this cohort. Age and overdue rates are unavailable.")
    cards(
        [
            (
                "Due or overdue",
                f"{m['due']:,}",
                percentage(m["due_rate"]) + " of pending",
                AMBER,
            ),
            ("Pending 30+ days", f"{m['old']:,}", "Age since creation", NAVY),
            ("Documentation complete", percentage(m["docs"]), "All referrals", TEAL),
            (
                "Duplicate candidates",
                f"{m['duplicates']:,}",
                "Flagged referral rows",
                NAVY,
            ),
        ]
    )
    with st.container(key="panel_work"):
        title(
            "Pending and overdue workload",
            f"Pending rate uses all referrals. ▲ Above the pooled overdue share of {percentage(m['late_rate'])} among pending referrals."
            if active
            else "Pending rate uses all referrals.",
        )

        def flag(x):
            rate = x["late_rate"]
            return (
                f"<mark>▲ {percentage(rate)}</mark>"
                if rate is not None and rate > m["late_rate"]
                else percentage(rate)
            )

        table(
            "Clinic|All referrals|Pending|Pending rate|Overdue|Overdue share|Due today|Due or overdue",
            [
                [
                    k,
                    f"{x['total']:,}",
                    f"{x['pending']:,}",
                    percentage(x["pending_rate"]),
                    f"{x['late']:,}",
                    flag(x),
                    x["today"],
                    f"{x['due']:,}",
                ]
                for k, x in groups.items()
            ],
        )
    a, b = st.columns(2)
    with a, st.container(key="panel_age"):
        title(
            "Age of pending referrals",
            "Mean days since creation · select a bar to filter both dashboards",
        )
        if active:
            bars(
                list(active),
                [x["avg"] for x in active.values()],
                [f"{x['avg']:.1f} d" for x in active.values()],
                [
                    f"{k} · {x['pending']:,} pending<br>{x['old']:,} aged 30+ days"
                    for k, x in active.items()
                ],
                TEAL,
                select=True,
            )
        else:
            caption("No pending referrals")
    with b, st.container(key="panel_docs"):
        title(
            "Documentation completeness",
            "All statuses · hover for missing document counts",
        )
        bars(
            list(groups),
            [x["docs"] for x in groups.values()],
            [percentage(x["docs"]) for x in groups.values()],
            [
                f"{k} · {x['missing']:,} missing of {x['total']:,}"
                for k, x in groups.items()
            ],
            NAVY,
            1,
        )
    with st.container(key="panel_issues"):
        title(
            "Follow-up barriers and duplicate review",
            "The first three counts use pending referrals. Missing information can overlap. Duplicate counts include both sides of a candidate match.",
        )
        table(
            "Clinic|Pending 30+ days|Pending missing docs|Pending missing ID|All missing docs|Duplicate rows",
            [
                [
                    k,
                    *[
                        f"{x[i]:,}"
                        for i in ("old", "no_docs", "no_id", "missing", "duplicates")
                    ],
                ]
                for k, x in groups.items()
            ],
        )
    caption(
        "Clinics have different age distributions by design. Differences cannot establish staff performance."
    )


def risk_chart(means, key, other, warning, scale):
    fig = go.Figure()
    for scenario, color in [("Moderate", NAVY), (other, warning)]:
        values = means.loc[scenario].loc[d.ARMS, key]
        fig.add_bar(
            name=scenario,
            y=d.ARMS,
            x=values.tolist(),
            orientation="h",
            marker_color=color,
            text=[percentage(x) for x in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=scenario
            + " · %{y}<br>%{x:.2%} of due referrals<extra></extra>",
        )
    fig.update_layout(
        barmode="group",
        legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0),
        bargroupgap=0.1,
    )
    fig.update_xaxes(range=[0, scale], showticklabels=False)
    fig.update_yaxes(autorange="reversed", ticklabelstandoff=6)
    chart(fig, 222)


def workflow(rows, pairs):
    a, b, c = st.columns([2, 1, 1], vertical_alignment="bottom")
    scenario = a.selectbox(
        "Simulation scenario",
        list(d.SCENARIOS),
        key="rd_scenario",
        filter_mode=None,
        persist_state="session",
    )
    b.button(
        "Reset filters",
        on_click=lambda: S.update(rd_scenario="Moderate"),
        width="stretch",
    )
    sample = rows[rows.Scenario == scenario]
    with c:
        download(sample, f"workflow-{scenario}.csv")
    means = d.experiment(rows)
    selected = means.loc[scenario]
    rd = selected.loc["ReferralDesk"]
    diff = 100 * (rd.Missed - selected.loc["Enhanced Excel", "Missed"])
    change = (
        f"{abs(diff):.2f} percentage points {'higher' if diff > 0 else 'lower'} than Enhanced Excel"
        if diff
        else "the same as Enhanced Excel"
    )
    note(
        f"<b>{scenario}</b> · {d.SCENARIOS[scenario]}. ReferralDesk’s missed identification rate is <b>{change}</b>.",
        diff > 0,
    )
    with st.container(key="panel_compare"):
        title(
            "Workflow comparison",
            f"30 paired runs · {sample['Batch Size'].iloc[0]} referrals per run · average of run percentages. Excel workflows simulated in Python.",
        )
        table(
            "Workflow|Status accuracy|Missed follow-up identification|Reconciliation accuracy|Due uninspected",
            [
                [
                    arm,
                    *[
                        meter(selected.loc[arm, key], tone)
                        for key, tone in zip(d.RATES, [TEAL, AMBER, TEAL, NAVY])
                    ],
                ]
                for arm in d.ARMS
            ],
        )
        caption(
            "Missed cases were absent from the follow-up list. Uninspected cases also include work beyond staff capacity. Both use all truly due cases."
        )
    title(
        "ReferralDesk minus Enhanced Excel",
        "Paired mean differences in percentage points · approximate 95% confidence intervals across 30 seeds",
    )
    differences = d.gaps(sample)
    labels = [
        "Status accuracy",
        "Missed follow-up identification",
        "Reconciliation accuracy",
    ]
    cards(
        [
            (
                label,
                f"{v:+.2f} pp",
                f"95% CI   {lo:+.2f} to {hi:+.2f}",
                NAVY if i != 1 else TEAL,
            )
            for i, (label, (v, lo, hi)) in enumerate(zip(labels, differences.values()))
        ]
    )
    a, b = st.columns(2)
    for col, name, heading, key, other, tone, limit, detail in [
        (
            a,
            "sync",
            "Sync outage · missed identification",
            "Missed",
            "Outage",
            RED,
            0.25,
            "Manual source stays available · scale 0–25%",
        ),
        (
            b,
            "staff",
            "Staff capacity · due uninspected",
            "Uninspected",
            "Limited",
            AMBER,
            1,
            "60 vs 15 inspection slots per queue · scale 0–100%",
        ),
    ]:
        with col, st.container(key="panel_" + name):
            title(heading, "Fixed comparison · " + detail)
            risk_chart(means, key, other, tone, limit)
            before, after = [
                means.loc[(s, "ReferralDesk"), key] for s in ["Moderate", other]
            ]
            note(
                f"ReferralDesk · {'missed during outage' if key == 'Missed' else 'uninspected with limited staff'} rose from <b>{before:.2%}</b> to <b>{after:.2%}</b>.",
                True,
            )
    result, (gap, lo, hi) = d.pair_results(pairs)
    extra = result.loc["S6"] - result.loc["W0"]
    with st.container(key="panel_pairs"):
        title(
            "Duplicate detection trade-off",
            "Separate held-out study · 30 runs of 1,200 referrals · operational matching unchanged",
        )
        st.markdown(
            f"Weighted matching found **{extra.tp:,.0f} more true pairs** and produced **{extra.fp:,.0f} more false positives** than exact matching. Its F1 difference versus a seven-day window was {gap:+.2f} pp (95% CI {lo:+.2f} to {hi:+.2f})."
        )
        with st.expander("Compare matching rules"):
            table(
                "Rule|Precision|Recall|F1|True positives|False positives|Missed pairs|Reviews per run",
                [
                    [
                        label,
                        percentage(x.precision),
                        percentage(x.recall),
                        percentage(x.f1),
                        f"{x.tp:,.0f}",
                        f"{x.fp:,.0f}",
                        f"{x.fn:,.0f}",
                        f"{x.reviews:.2f}",
                    ]
                    for label, (_, x) in zip(
                        ["Exact", "1 day", "3 days", "7 days", "Weighted"],
                        result.iterrows(),
                    )
                ],
            )
            caption(
                "Means for rates and review load. Error counts are totals across runs. Missing IDs make some pairs unreachable."
            )
            download(pairs, "held-out-rules.csv")
    caption(
        "Synthetic assumptions only. These intervals describe simulation variability. No actual contacts, clinical outcomes or financial effects were measured."
    )


def show(view, loader=source):
    st.html(Path(__file__).with_name("dashboard.css"))
    study = view == "Workflow Evaluation"
    scope = (
        "Controlled experiments"
        if study
        else "Referral benchmark &nbsp; / &nbsp; 11 October 2026"
    )
    st.html(
        f'<div class="rd-head"><div><small>{scope}</small><h1>{view}</h1></div><span class="sample">Synthetic data only</span></div>'
    )
    try:
        if study:
            runs, pairs = loader("WorkflowRuns.csv"), loader("PairTrials.csv")
        else:
            data = loader("ReferralSnapshot.csv")
    except (OSError, ValueError):
        if loader is not source:
            raise
        st.warning(
            "The validated synthetic files are missing or have changed. Run `python prepare_dashboards.py` from the project directory and refresh."
        )
        return
    if study:
        workflow(runs, pairs)
        return
    rows = controls(data)
    if rows.empty:
        st.info("No matching referrals. Select both dates or reset filters.")
        return
    m = d.metrics(rows)
    groups = {k: d.metrics(g) for k, g in rows.groupby("Clinic")}
    if view == "Executive Overview":
        executive(rows, m, groups)
    else:
        operations(m, groups)
    a, b = st.columns([4, 1], vertical_alignment="center")
    with a:
        caption(
            f"{len(rows):,} synthetic referrals · Creation dates select a cohort. Status is fixed at the check date. Filters carry between benchmark views."
        )
    with b:
        download(rows, "referral-cohort.csv")
