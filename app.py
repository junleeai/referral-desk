"""Streamlit entry point. Query and staff workflows are independent of widget state."""

from contextlib import closing
from datetime import timedelta
import json
import logging
import sqlite3

import streamlit as st
import operations as ops
from dashboards import VIEWS
from pipeline import AS_OF, CLINICS, ROOT, SAMPLE, UPDATE, FIELDS, connect, run, sync
from presentation import dashboard, facts, summary
from workflow import OUTCOMES, Conflict, save, snapshot

st.set_page_config(page_title="ReferralDesk", layout="wide", initial_sidebar_state="auto")
st.html(ROOT / "desk.css")
S = st.session_state
NAV = {
    "Overview": "dashboard",
    "Referral worklist": "table_rows",
    "Follow-ups": "event_available",
    "Quality review": "fact_check",
    "Referral details": "description",
    "Sync monitor": "sync",
}
LISTS = ("Referral worklist", "Follow-ups", "Quality review")
S.setdefault("section", "Overview")
S.setdefault("generation", 0)
S.setdefault("ref", "")
S.setdefault("return_to", "Referral worklist")


def go(section, ref=""):
    S.generation += 1
    if ref:
        S.return_to = S.section if S.section in LISTS else S.return_to
        S.ref = ref
    S.section = section


def reset_scope():
    S.ref = ""
    S.generation += 1
    for name in LISTS:
        S[name + "page"] = 1
        S[name + "specialty"] = ""


def reset_list(name):
    defaults = dict(
        page=1,
        term="",
        specialty="",
        issue="",
        dates=(),
        size=10,
        sort="Next contact" if name == "Follow-ups" else "Newest first",
    )
    if name != "Follow-ups":
        defaults["status"] = ""
    if name != "Quality review":
        defaults["due"] = ""
    if name != "Referral worklist":
        defaults["review"] = "Unresolved" if name == "Quality review" else ""
    for key, value in defaults.items():
        S[name + key] = value
    S.generation += 1


def start_page(key):
    S[key] = 1
    S.generation += 1


def move(key, delta):
    S[key] += delta
    S.generation += 1


def open_row(key, ids, generation):
    selected = S[key].selection.rows
    if selected and generation == S.generation and 0 <= selected[0] < len(ids):
        go("Referral details", ids[selected[0]])


def sidebar():
    with st.sidebar:
        st.html(
            '<div class="brand"><div class="mark"></div>ReferralDesk</div><div class="kicker">Workspace</div>'
        )
        for name, icon in {**NAV, **VIEWS}.items():
            if name == next(iter(VIEWS)):
                st.html('<div class="kicker">Analytics</div>')
            st.button(
                name,
                key="nav_" + icon,
                type="primary" if S.section == name else "secondary",
                icon=f":material/{icon}:",
                width="stretch",
                on_click=go,
                args=(name,),
            )
        st.divider()
        if S.section in VIEWS:
            st.html('<div class="rd-guide">Read-only analytics · independent of worklist edits</div>')
            return
        st.html('<div class="kicker">Worklist scope</div>')
        st.selectbox(
            "Clinic",
            ["", *CLINICS],
            format_func=lambda c: c.replace("_", " ") or "All clinics",
            key="clinic",
            on_change=reset_scope,
            persist_state="session",
        )
        st.date_input(
            "Check date",
            AS_OF,
            key="day",
            format="YYYY-MM-DD",
            on_change=reset_scope,
            persist_state="session",
            help="Follow-ups default to creation plus seven days. The check date does not rewind the data.",
        )
        st.caption("Clinic filters change the view only. They do not restrict access.")
        st.divider()
        st.html('<span class="sample">Synthetic data only</span>')


def title(name, org=False):
    a, b = st.columns([5, 1], vertical_alignment="center")
    with a:
        st.title(name, anchor=False)
        scope = "Organization-wide" if org else (S.clinic.replace("_", " ") or "All clinics")
        suffix = "EHR event feed" if org else f"Check date · {S.day:%b %d, %Y}"
        st.html(f'<div class="subline">{scope} &nbsp; / &nbsp; {suffix}</div>')
    b.button("Refresh", icon=":material/refresh:", key="refresh", on_click=go, args=(S.section,))
    if "notice" in S:
        level, message = S.pop("notice")
        getattr(st, level)(message)


def download(f):
    with closing(connect()) as db:
        return ops.export_csv(db, f)


def overview(db):
    title("Operational overview")
    with st.spinner("Calculating clinic totals…"):
        totals, clinics = ops.overview(db, S.day, S.clinic)
    if not totals["total"]:
        st.info(
            "No referrals are available in this scope. Choose another clinic or import a synthetic batch."
        )
        return
    for panel in dashboard(totals, clinics):
        st.html(panel)
    st.html(
        facts(
            "Quality flags by reason",
            [
                ("Missing patient ID", f"{totals['missing_id']:,}"),
                ("Missing code", f"{totals['missing_code']:,}"),
                ("Missing documents", f"{totals['documents']:,}"),
                ("Possible duplicate rows", f"{totals['duplicates']:,}"),
            ],
        )
    )
    st.caption(
        "Flags can overlap. Local decisions leave the source counts intact. Only pending referrals can be overdue."
    )


def pager(key, total, number, size):
    last = max(1, (total + size - 1) // size)
    if S.get(key) != number:
        S[key] = number
    with st.container(horizontal=True, vertical_alignment="center"):
        st.button("Previous", key=key + "_prev", disabled=number <= 1, on_click=move, args=(key, -1))
        st.number_input(
            "Page", min_value=1, max_value=last, key=key, width=108, label_visibility="collapsed", step=1
        )
        st.caption(f"of {last:,}")
        st.button("Next", key=key + "_next", disabled=number >= last, on_click=move, args=(key, 1))


def filters(db, name):
    key = name + "page"
    options = dict(on_change=start_page, args=(key,), persist_state="session")
    follow, review = name == "Follow-ups", name == "Quality review"

    def choose(label, suffix, values, placeholder=None):
        return st.selectbox(
            label,
            ([""] if placeholder else []) + list(values),
            key=name + suffix,
            format_func=lambda x: x or placeholder,
            **options,
        )

    with st.container(border=True):
        a, b, c, d = st.columns([1.55, 1, 1, 1], vertical_alignment="bottom")
        with a:
            term = st.text_input(
                "Search",
                placeholder="Referral or patient ID",
                key=name + "term",
                max_chars=100,
                icon=":material/search:",
                **options,
            )
        with b:
            specialty = choose(
                "Specialty", "specialty", ops.specialties(db, S.clinic), "All specialties"
            )
        with c:
            status = "Pending" if follow else choose("Status", "status", ops.STATUSES, "All statuses")
            due = choose("Next contact", "due", ops.DUE, "All pending") if follow else ""
        with d:
            issue = choose(
                "Quality flag",
                "issue",
                ops.ISSUES if review else [*ops.ISSUES, "Any issue", "No issues"],
                "All flags" if review else "All records",
            )
        a, b, c, d = st.columns([1.55, 1, 1, 1], vertical_alignment="bottom")
        with a:
            dates = st.date_input("Created between", value=(), key=name + "dates", **options)
        with b:
            if review:
                state = choose("Review state", "review", ["Unresolved", *ops.STATES, "All states"])
                state = "" if state == "All states" else state
            else:
                state = ""
                if not follow:
                    due = choose("Follow-up", "due", ops.DUE, "Any timing")
                else:
                    state = choose("Review state", "review", ["Unresolved", *ops.STATES], "All records")
        with c:
            sorts = list(ops.SORTS)
            if follow:
                sorts.insert(0, sorts.pop(sorts.index("Next contact")))
            order = choose("Sort by", "sort", sorts)
        with d:
            st.button("Reset filters", on_click=reset_list, args=(name,), width="stretch")
        if len(dates) == 1:
            st.info("Choose an end date to apply the range.")
            return None
    return ops.Filters(
        S.day,
        S.clinic,
        term,
        specialty,
        status,
        dates[0] if dates else None,
        dates[1] if dates else None,
        (issue or "Any issue") if review else issue,
        due,
        state,
        order,
    )


def worklist(db, name):
    review = name == "Quality review"
    follow = name == "Follow-ups"
    if review:
        S.setdefault("review_tab", "Source flags")
        rejected = S.review_tab == "Rejected events"
        title(name, rejected)
        tab = st.segmented_control(
            "Review queue",
            ["Source flags", "Rejected events"],
            required=True,
            key="review_tab",
            label_visibility="collapsed",
        )
        if tab == "Rejected events":
            investigations(db)
            return
    else:
        title(name)
    f = filters(db, name)
    if not f:
        return
    key = name + "page"
    top = st.container()
    with top:
        heading, sizing, export = st.columns([3, 1, 1], vertical_alignment="center")
        size = sizing.selectbox(
            "Rows per page",
            [10, 25, 50, 100],
            format_func=lambda n: f"{n} rows",
            key=name + "size",
            label_visibility="collapsed",
            on_change=start_page,
            args=(key,),
            persist_state="session",
        )
    with st.spinner("Loading matching referrals…"):
        total, number, rows = ops.page(db, f, S.get(key, 1), size)
    if not rows:
        st.info("No referrals match these filters. Reset the filters or select another clinic.")
        return
    start = (number - 1) * size + 1
    label = "referral" if total == 1 else "referrals"
    heading.markdown(f"**{total:,} {label}** &nbsp; · &nbsp; {start:,}–{start + len(rows) - 1:,} shown")
    export.download_button(
        "Export CSV",
        data=lambda: download(f),
        file_name="referral_worklist.csv",
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
        help="All matching records, across all pages.",
        width="stretch",
    )
    data = []
    for r in rows:
        row = {
            "Referral": r["referral_id"],
            "Patient": r["patient_id"] or "Missing",
            "Clinic": r["clinic_id"].replace("_", " "),
            "Specialty": r["specialty"],
        }
        if not follow:
            row["Status"] = [r["status"]]
        row["Age"] = f"{r['age']} d" if r["age"] >= 0 else "—"
        if not review:
            row.update(
                {"Next contact": r["due_date"] or "—", "Timing": [r["timing"]] if r["timing"] else []}
            )
        if follow:
            row.update(
                {
                    "Assigned to": r["assigned_to"] or "Unassigned",
                    "Last contact": (r["logged_utc"] or "—")[:10],
                }
            )
        else:
            row["Quality flags"] = r["issues"] or "—"
        if review:
            row["Review state"] = r["review_state"]
        data.append(row)
    ids = tuple(r["referral_id"] for r in rows)
    generation = S.generation
    table_key = f"grid_{generation}_{name}_{number}"
    st.dataframe(
        data,
        hide_index=True,
        width="stretch",
        height=min(530, 39 + 42 * len(rows)),
        row_height=42,
        key=table_key,
        selection_mode="single-row",
        on_select=lambda: open_row(table_key, ids, generation),
        column_config={
            "Status": st.column_config.MultiselectColumn(
                options=ops.STATUSES, color=["orange", "blue", "green", "gray"], width=120
            ),
            "Timing": st.column_config.MultiselectColumn(
                options=["Overdue", "Due today", "Upcoming"], color=["red", "orange", "blue"], width=116
            ),
            "Age": st.column_config.TextColumn(width=58),
        },
    )
    left, right = st.columns([1, 1.15], vertical_alignment="center")
    with left:
        st.caption("Select a row to open its details. Sort by applies to all pages.")
    with right:
        pager(key, total, number, size)
    with st.container(horizontal=True, vertical_alignment="center"):
        selected = st.selectbox(
            "Referral on this page",
            ids,
            key="pick_" + table_key,
            width=220,
            label_visibility="collapsed",
        )
        st.button("Open details", on_click=go, args=("Referral details", selected))


def submit(token, generation, prefix, review):
    # The callback receives the token from the rendered form, before the next script run.
    if (
        generation != S.generation
        or (
            token.kind == "referral"
            and (
                S.section != "Referral details"
                or S.ref != token.item
                or (S.clinic and token.clinic != S.clinic)
            )
        )
        or (
            token.kind == "event"
            and (S.section != "Quality review" or str(S.get("event_id")) != token.item)
        )
    ):
        S.notice = ("error", "Selection changed. Reopen the intended record before saving.")
        return
    try:
        values = (
            dict(state=S[prefix + "state"])
            if review
            else dict(
                day=S.day,
                next_date=S[prefix + "date"],
                assigned=S[prefix + "assigned"],
                outcome=S[prefix + "outcome"],
            )
        )
        with closing(connect()) as db:
            save(db, token, S[prefix + "actor"], S[prefix + "note"], **values)
        action = "Review" if review else "Follow-up"
        S.notice = ("success", f"{action} saved for {token.kind} {token.item}.")
        S.generation += 1
    except (ValueError, Conflict) as exc:
        S.notice = ("error", str(exc))
    except Exception:
        S.notice = ("error", "Could not confirm the write. Refresh and check history before retrying.")


def activity_form(row, review=False):
    token = snapshot(row)
    prefix = f"{'review' if review else 'contact'}_{S.generation}_{token.kind}_{token.item}_"
    with st.form(prefix + "form"):
        st.subheader("Review decision" if review else "Log follow-up", anchor=False)
        a, b = st.columns(2)
        a.text_input("Staff alias", max_chars=60, key=prefix + "actor")
        if review:
            b.selectbox(
                "Review state",
                ops.STATES,
                index=ops.STATES.index(row["review_state"]),
                key=prefix + "state",
            )
        else:
            b.selectbox("Outcome", OUTCOMES, key=prefix + "outcome")
            c, d = st.columns(2)
            c.text_input(
                "Assign to",
                value=row["assigned_to"] or "",
                placeholder="Defaults to staff alias",
                max_chars=60,
                key=prefix + "assigned",
            )
            d.date_input(
                "Next contact", value=S.day + timedelta(days=3), min_value=S.day, key=prefix + "date"
            )
        st.text_area(
            "Reason for decision" if review else "Action note",
            key=prefix + "note",
            placeholder="Fictional details only",
            max_chars=1000,
            height=88,
        )
        st.form_submit_button(
            "Save review" if review else "Save follow-up",
            type="primary",
            on_click=submit,
            args=(token, S.generation, prefix, review),
        )


def label_for(key):
    return key.replace("_", " ").title().replace(" Id", " ID").replace("Utc", "UTC")


def display(key, value):
    if not value and value != 0:
        return "—"
    if key.endswith("_utc") and isinstance(value, str):
        return value[:19].replace("T", " ")
    if key == "clinic_id":
        return value.replace("_", " ")
    return value


def log_table(label, rows):
    st.subheader(label, anchor=False)
    if rows:
        st.dataframe(
            [{label_for(k): display(k, v) for k, v in r.items()} for r in rows],
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("No activity recorded.")


def details(db):
    title("Referral details")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.button("Back to list", icon=":material/arrow_back:", on_click=go, args=(S.return_to,))
        ref = st.text_input(
            "Exact referral ID",
            placeholder="Enter referral ID",
            label_visibility="collapsed",
            key="lookup",
            width=230,
        )
        if st.button("Find referral"):
            S.ref = ref.strip()
            S.generation += 1
    if not S.ref:
        st.info("Open a row from a worklist or enter the exact referral ID above.")
        return
    row = ops.detail(db, S.ref, S.clinic, S.day)
    if not row:
        st.warning("No matching referral in this clinic scope.")
        return
    st.html(
        facts(
            "Simulated EHR · " + S.ref,
            [
                (label_for(k), display(k, row[k]) if row[k] else "Missing")
                for k in (
                    "patient_id",
                    "clinic_id",
                    "specialty",
                    "status",
                    "diagnosis_code",
                    "documents_complete",
                    "created_date",
                    "updated_at_utc",
                )
            ],
        )
    )
    source, contacts = ops.history(db, S.ref)
    if row["issues"]:
        st.warning(row["issues"] + " · " + row["review_state"])
        if row["possible_duplicate"]:
            peers = ops.related(db, row)
            st.caption(
                "Same patient, clinic, specialty and creation day. Check both orders before deciding."
            )
            with st.container(horizontal=True):
                for peer in peers:
                    st.button(
                        "View " + peer["referral_id"],
                        on_click=go,
                        args=("Referral details", peer["referral_id"]),
                    )
    st.html(
        facts(
            "Local coordination",
            [
                ("Assigned to", row["assigned_to"] or "Unassigned"),
                ("Last contact (UTC)", display("logged_utc", row["logged_utc"])),
                ("Last outcome", row["outcome"]),
                ("Next contact", row["due_date"]),
                ("Timing", row["timing"]),
                ("Attempts", len(contacts)),
            ],
        )
    )
    can_contact = row["status"] == "Pending" and row["patient_id"]
    if not row["patient_id"]:
        st.info("Follow-up is blocked until a source correction supplies a patient ID.")
    if can_contact and row["issues"]:
        a, b = st.columns(2)
        with a:
            activity_form(row)
        with b:
            activity_form(row, True)
    elif can_contact:
        activity_form(row)
    elif row["issues"]:
        activity_form(row, True)
    log_table("Contact attempts · UTC", contacts)
    log_table("Review history · UTC", ops.review_log(db, "referral", S.ref))
    log_table("Source history", [dict(zip(FIELDS, json.loads(r["snapshot"]))) for r in source])


def investigations(db):
    st.caption(
        "Organization-wide · Rejected deliveries may lack a valid clinic. Decisions retain the submitted JSON."
    )
    state = st.selectbox(
        "Investigation status",
        ["Unresolved", *ops.STATES, "All states"],
        key="investigation",
        on_change=start_page,
        args=("invpage",),
    )
    number = S.get("invpage", 1)
    total, rows = ops.rejected(db, "" if state == "All states" else state, number)
    if not rows:
        st.info("No rejected deliveries match this review state.")
        if number > 1:
            st.button("First page", on_click=start_page, args=("invpage",))
        return
    st.write(f"**{total:,} rejected events**")
    st.dataframe(
        [
            {
                label_for(k): display(k, v)
                for k, v in r.items()
                if k not in ("revision", "run_id", "rejected_json")
            }
            for r in rows
        ],
        hide_index=True,
        width="stretch",
    )
    pager("invpage", total, number, 10)
    event = st.selectbox("Event number", [r["position_id"] for r in rows], key="event_id")
    row = next(r for r in rows if r["position_id"] == event)
    st.warning(row["reason"])
    with st.expander("Original delivery"):
        st.json(json.loads(row["rejected_json"]))
    activity_form(row, True)
    log_table("Investigation history · UTC", ops.review_log(db, "event", event))


def monitor(db):
    title("Sync monitor", True)
    runs, last_ok, pending = ops.monitor(db)
    if runs:
        r = runs[0]
        st.html(
            facts(
                "EHR synchronization",
                [
                    ("Latest run", r["state"].capitalize()),
                    ("Last success (UTC)", display("finished_utc", last_ok)),
                    ("Pending investigation", pending),
                    ("Retries", r["retries"]),
                ],
            )
        )
        if r["error"]:
            st.error(r["error"])
        st.html(
            summary(
                [
                    (
                        "Events processed",
                        sum(r[k] for k in ("inserted", "updated", "unchanged", "stale", "rejected")),
                        "Latest run",
                        "var(--ink)",
                    ),
                    ("New referrals", r["inserted"], "Inserted", "var(--teal)"),
                    (
                        "Updated",
                        r["updated"],
                        f"{r['stale']} stale · {r['unchanged']} unchanged",
                        "var(--ink)",
                    ),
                    ("Rejected", r["rejected"], "Latest run", "var(--red)"),
                ]
            )
        )
        if st.button("Review rejected events"):
            S.review_tab = "Rejected events"
            go("Quality review")
            st.rerun()
        log_table(
            "Recent runs · UTC",
            [
                {
                    k: r[k]
                    for k in (
                        "started_utc",
                        "state",
                        "retries",
                        "inserted",
                        "updated",
                        "unchanged",
                        "stale",
                        "rejected",
                        "error",
                        "end_position",
                    )
                }
                for r in runs
            ],
        )
        st.caption("Latest 25 runs. Retry counts are recorded per run. Refresh to see new activity.")
    else:
        st.info(
            "No API runs recorded. Start the local EHR and polling client to see synchronization activity."
        )
    if run(db, "SELECT 1 FROM referrals WHERE referral_id='REF001'").fetchone():
        st.subheader("Sample CSV", anchor=False)
        st.caption(
            "Imports the four bundled updates separately from API monitoring. Pause the poller first."
        )
        if st.button("Sync sample updates"):
            result = sync(db, UPDATE)
            st.success(" · ".join(f"{n} {k}" for k, n in result.items()))


def main():
    sidebar()
    if S.section in VIEWS:
        from dashboard_ui import show
        show(S.section)
        return
    if not S.day:
        st.info("Choose a check date to continue.")
        return
    with closing(connect()) as db:
        ops.initialize(db)
        if not run(db, "SELECT 1 FROM referrals LIMIT 1").fetchone():
            sync(db, SAMPLE)
        db.commit()
        # One read snapshot for the count, visible page and supporting history.
        if isinstance(db, sqlite3.Connection):
            run(db, "BEGIN")
        else:
            run(db, "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        if S.section in LISTS:
            worklist(db, S.section)
        else:
            {"Overview": overview, "Referral details": details, "Sync monitor": monitor}[S.section](db)


try:
    main()
except ValueError as exc:
    st.error(str(exc))
except Exception as exc:
    logging.error("Workspace failure (%s)", type(exc).__name__)
    st.error("This view could not be loaded. Check the local database and refresh the page.")
