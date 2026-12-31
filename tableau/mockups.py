"""Render static review images from the validated default snapshot and experiments."""

from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright
from statistics import mean, stdev
from math import sqrt
import sys
from acceptance import DOCS, verify

src = Path(sys.argv[1])
tables = verify(src / "ReferralSnapshot.csv")
d = pd.read_csv(src / "ReferralSnapshot.csv")
r = pd.read_csv(src / "WorkflowRuns.csv")
navy = "#102F49"
teal = "#006E68"
amber = "#995000"
red = "#AC352B"

css = """*{box-sizing:border-box}body{margin:0;color:#102F49;background:#F1F5F8;font:16px/1.3 Arial,sans-serif;font-variant-numeric:tabular-nums}header{height:68px;background:#102F49;display:flex;align-items:center;color:white;padding:0 40px;gap:32px}
header b{font-size:23px;margin-right:22px;letter-spacing:-.7px}nav{height:68px;display:flex;align-items:center;font-size:16px;color:#D2E0EC;border-bottom:4px solid transparent;padding:4px 3px 0}
.active{color:#fff;font-weight:bold;border-color:#66D5C6}header small{margin-left:auto;color:#B3F0E7;font-weight:600;letter-spacing:1.6px;font-size:13px}
main{padding:0 40px}
.title{display:flex;align-items:center;gap:16px;height:112px}.title>div:first-child{margin-right:auto}
h1{font-size:32px;letter-spacing:-.7px;margin:0 0 4px}p{margin:0;color:#466076;font-size:16px}
select{appearance:none}label{font-size:13px;color:#425E73;font-weight:bold}label div{margin-top:5px;border:1px solid #BCCDD8;background:white;color:#16344F;font-size:16px;border-radius:5px;padding:10px 12px;min-width:146px;font-weight:400}label span{color:#006E68;margin-left:20px;float:right;font-weight:bold}
section{display:flex;gap:20px;margin-bottom:20px}article{min-width:0;flex:1;background:white;border:1px solid #D7E2EA;border-radius:10px;padding:18px 24px}
.cards article{height:136px;padding:18px 22px;border-top:4px solid var(--tone)}
.cards b{color:#3E586D;font-size:16px}strong{font-size:35px;display:block;letter-spacing:-.6px;margin:3px 0 4px;color:var(--tone)}
.cards p{font-size:15px}h2{font-size:20px;margin:0 0 5px;letter-spacing:-.3px}article>p{font-size:15px}
.row{display:grid;grid-template-columns:106px 1fr 85px 76px;align-items:center;gap:12px;margin-top:19px}
.row em,.row b,.row small{text-align:right;font-style:normal}.row small{color:#466076;font-size:15px}
.track{background:#EDF2F6;height:16px;border-radius:3px;overflow:hidden}.track div{height:100%;border-radius:3px}
table{width:100%;border-collapse:collapse;font-size:16px;margin-top:12px;white-space:nowrap}td,th{padding:7px 10px;text-align:right;border-top:1px solid #E1E9EF}th{font-size:14px;color:#465F73;background:#F2F6F9}td:first-child,th:first-child{text-align:left;font-weight:bold}td:first-child{color:#123953}tbody tr:last-child td{border-bottom:1px solid #E1E9EF}
footer{color:#445F74;font-size:15px;display:flex;align-items:center;justify-content:space-between}footer b{font-size:13px;letter-spacing:.8px;color:#48667C}
.barcell{display:flex;align-items:center;justify-content:right;gap:12px}.barcell .track{width:108px;height:11px}.barcell b{width:66px}
.duo{display:grid;grid-template-columns:148px 1fr 70px;gap:5px 12px;align-items:center;margin-top:16px;font-size:15px}
.duo .track{height:11px}.duo b{text-align:right}.duo span{grid-row:span 2;font-size:16px}
.key{margin:14px 0 8px;display:flex;gap:24px;color:#425D74;font-size:14px}i{display:inline-block;width:11px;height:11px;margin-right:7px;border-radius:2px}
.gaps{display:grid;grid-template-columns:repeat(3,1fr);margin-top:14px;gap:22px}
.gaps div{border-left:3px solid #006E68;padding-left:14px}.gaps b{display:block;font-size:20px;margin-top:5px}.gaps span{font-size:15px;font-weight:400;color:#455F72;margin-left:8px}
"""
css += """
.columns{height:166px;display:flex;gap:14px;align-items:end;text-align:center}
.columns div{flex:1}.columns b{display:block;font-size:16px}.columns span{color:#466076;font-size:14px;font-weight:400}
.columns i{display:block;width:60%;margin:5px auto;background:#102F49;border-radius:4px 4px 0 0}
.priority{font-weight:bold;color:#995000;background:#FFF3DB;padding:4px 7px;border-radius:4px}
.band{display:grid;align-items:center;gap:12px;margin-top:18px;grid-template-columns:75px 1fr 98px 65px}
.band b,.band span{text-align:right}.band span{color:#466076}
.band .track{height:17px}
.bandhead{margin-top:13px;font-size:14px;color:#466076;font-weight:bold}
.mid article:first-child{flex:1.55}.mid td,.mid th{padding:7px 8px}
.mid .band{margin-top:15px;grid-template-columns:68px 1fr 66px 0;gap:9px}.mid .bandhead{margin-top:14px}
"""
tabs = ["Executive Overview", "Clinic Operations", "Workflow Evaluation"]


def start(i, title, desc, filters):
    return (
        '<!doctype html><meta charset="utf-8"><style>'
        + css
        + "</style><header><b>ReferralDesk</b>"
        + "".join(
            f'<nav class="{"active" if j == i else ""}">{t}</nav>'
            for j, t in enumerate(tabs)
        )
        + '<small>SYNTHETIC DATA</small></header><main><div class="title"><div><h1>'
        + title
        + "</h1><p>"
        + desc
        + "</p></div>"
        + "".join(f"<label>{k}<div>{v}<span>⌄</span></div></label>" for k, v in filters)
        + "</div>"
    )


def finish(note):
    return (
        "<footer>"
        + note
        + "<b>TABLEAU DESIGN CONCEPT &nbsp; / &nbsp; STATIC PREVIEW</b></footer></main>"
    )


def cards(items):
    return (
        '<section class="cards">'
        + "".join(
            f'<article style="--tone:{tone}"><b>{k}</b><strong>{v}</strong><p>{hint}</p></article>'
            for k, v, hint, tone in items
        )
        + "</section>"
    )


def article(title, hint, body):
    return "<article><h2>" + title + "</h2><p>" + hint + "</p>" + body + "</article>"


def table(headers, items):
    return (
        "<table><thead><tr>"
        + "".join(f"<th>{x}</th>" for x in headers.split("|"))
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in items
        )
        + "</tbody></table>"
    )


def track(v, col):
    return f'<div class="track"><div style="width:{v * 100}%;background:{col}"></div></div>'


def cell(v, col):
    return '<div class="barcell">' + track(v, col) + f"<b>{v:.2%}</b></div>"


def bars(items, tot, color):
    maximum = max(n for _, n in items)
    return "".join(
        f'<div class="row"><span>{k}</span>{track(n / maximum, color)}<b>{n:,}</b><small>{n / tot:.2%}</small></div>'
        for k, n in items
    )


def layout(height, *items):
    return f'<section style="height:{height}px">' + "".join(items) + "</section>"


filters = [
    ("Clinic", "All clinics"),
    ("Specialty", "All specialties"),
    ("Created", "05 Aug – 11 Oct 2026"),
]


def count(g, k):
    return int(g[k].sum())


p = d[d["Pending Flag"] == 1]
q = count(d, "Quality Flag")
o = count(d, "Overdue Flag")
t = count(d, "Today Flag")


def snapshot():
    a = start(
        0,
        "Referral workload at a glance",
        f'<b style="color:{teal}">{o + t:,} of {len(p):,} pending referrals ({(o + t) / len(p):.2%})</b> are due or overdue on 11 October 2026.',
        filters,
    )
    a += cards(
        [
            ("Total referrals", f"{len(d):,}", "All current statuses", navy),
            ("Pending", f"{len(p):,}", f"{len(p) / len(d):.2%} of referrals", teal),
            ("Overdue", f"{o:,}", f"{o / len(p):.2%} of pending", red),
            ("Due today", f"{t:,}", "Excludes overdue", amber),
            ("Any quality flag", f"{q:,}", f"{q / len(d):.2%} of referrals", navy),
        ]
    )
    ages = sorted(d.groupby("Age Band"), key=lambda x: x[1]["Age Days"].min())
    peak = max(len(g) for k, g in ages)
    columns = (
        '<div class="columns">'
        + "".join(
            f'<div><b>{len(g):,} <span>{len(g) / len(d):.2%}</span></b><i style="height:{92 * len(g) / peak}px"></i>{k} days</div>'
            for k, g in ages
        )
        + "</div>"
    )
    a += layout(
        254,
        article(
            "Current status",
            "Count and share of all referrals",
            bars(
                [
                    (k, len(d[d.Status == k]))
                    for k in ["Pending", "Scheduled", "Completed", "Cancelled"]
                ],
                len(d),
                teal,
            ),
        ),
        article(
            "Age since referral creation",
            "All statuses, including completed and cancelled",
            columns,
        ),
    )
    a += layout(
        280,
        article(
            "Clinic overview",
            "Overdue share uses pending referrals. Quality counts each affected referral once.",
            table(
                "Clinic|Referrals|Pending|Overdue|Overdue share|Due today|Any quality flag",
                [
                    [
                        k,
                        f"{len(g):,}",
                        f"{count(g, 'Pending Flag'):,}",
                        f"{count(g, 'Overdue Flag'):,}",
                        cell(count(g, "Overdue Flag") / count(g, "Pending Flag"), teal),
                        count(g, "Today Flag"),
                        f"{count(g, 'Quality Flag'):,}",
                    ]
                    for k, g in d.groupby("Clinic")
                ],
            ),
        ),
    )
    return a + finish(
        "The creation filter selects a cohort. It does not reconstruct historical status."
    )


def operations():
    a = start(
        1,
        "Clinic follow-up priorities",
        "Pending work and source quality   /   Check date 11 October 2026",
        filters,
    )
    a += cards(
        [
            (
                "Due or overdue",
                f"{o + t:,}",
                f"{(o + t) / len(p):.2%} of pending",
                amber,
            ),
            (
                "Pending 30+ days",
                f"{len(p[p['Age Days'] >= 30]):,}",
                "Age since creation",
                navy,
            ),
            (
                "Documentation complete",
                f"{1 - d['Missing Docs'].mean():.2%}",
                "All referrals",
                teal,
            ),
            (
                "Duplicate candidates",
                f"{count(d, 'Duplicate Flag'):,}",
                "Flagged rows, both sides",
                navy,
            ),
        ]
    )

    def work(k, g):
        pend = g[g["Pending Flag"] == 1]
        rate = pend["Overdue Flag"].mean()
        tag = (
            f'<span class="priority">▲ {rate:.2%}</span>'
            if rate > o / len(p)
            else f"{rate:.2%}"
        )
        return [
            k,
            f"{len(pend):,}",
            f"{len(pend) / len(g):.2%}",
            f"{count(g, 'Overdue Flag'):,}",
            tag,
            count(g, "Today Flag"),
        ]

    def bands(labels, rows, color):
        head = (
            '<div class="band bandhead">Clinic'
            + "".join(f"<span>{x}</span>" for x in labels)
            + "</div>"
        )
        return head + "".join(
            f'<div class="band">{k}<div style="display:flex;align-items:center;gap:12px"><div style="flex:1">{track(v, color)}</div><b>{label}</b></div><b>{value}</b><span>{extra}</span></div>'
            for k, v, label, value, extra in rows
        )

    age = bands(
        ["Mean days", "30+ days", ""],
        [
            (
                k,
                g["Age Days"].mean() / 40,
                f"{g['Age Days'].mean():.1f}",
                f"{len(g[g['Age Days'] >= 30]):,}",
                "",
            )
            for k, g in p.groupby("Clinic")
        ],
        teal,
    )
    a += layout(
        270,
        article(
            "Pending and overdue workload",
            f"Pending % of all referrals. ▲ Overdue % of pending exceeds the pooled rate of {o / len(p):.2%}.",
            table(
                "Clinic|Pending|Pending %|Overdue|Overdue %|Today",
                [work(k, g) for k, g in d.groupby("Clinic")],
            ),
        ),
        article(
            "Age of pending referrals",
            "Mean age on a 0–40 day scale and count aged 30+ days.",
            age,
        ),
    ).replace("<section ", '<section class="mid" ')
    docs = bands(
        ["Complete", "Missing", "Flagged"],
        [
            (
                k,
                1 - g["Missing Docs"].mean(),
                f"{1 - g['Missing Docs'].mean():.2%}",
                f"{count(g, 'Missing Docs'):,}",
                count(g, "Duplicate Flag"),
            )
            for k, g in d.groupby("Clinic")
        ],
        navy,
    )
    due = bands(
        ["Due or overdue", "Missing docs", "No ID"],
        [
            (
                k,
                (count(g, "Overdue Flag") + count(g, "Today Flag")) / len(g),
                f"{count(g, 'Overdue Flag') + count(g, 'Today Flag'):,}",
                count(g, "Missing Docs"),
                count(g, "Missing ID"),
            )
            for k, g in p.groupby("Clinic")
        ],
        teal,
    )
    a += layout(
        270,
        article(
            "Documentation and duplicate review",
            "All statuses. Missing documents and potential duplicate rows.",
            docs,
        ),
        article(
            "Follow-up workload and missing information",
            "Bars show due share. Counts cover pending referrals only.",
            due,
        ),
    )
    return a + finish(
        "Clinic age distributions differ by design. Compare volumes and rates before assigning work."
    )


def study():
    a = start(
        2,
        "How reliable is each workflow?",
        "Paired simulation   /   30 runs per condition   /   Excel workflows modeled in Python",
        [("Scenario for table and intervals", "Moderate")],
    )
    for k, n, v in [
        ("correct", "Correct Status", "Batch Size"),
        ("missed", "Missed Due", "True Due"),
        ("matched", "Matched Records", "Batch Size"),
        ("left", "Uninspected Due", "True Due"),
    ]:
        r[k] = r[n] / r[v]
    means = r.groupby(["Scenario", "Workflow"]).mean(numeric_only=True)
    arms = ["Basic Excel", "Enhanced Excel", "ReferralDesk"]

    def avg(s, w, k):
        return means.loc[(s, w), k]

    a += layout(
        229,
        article(
            "Moderate manual errors",
            "240 referrals per run. Rates are averaged across seeds. Identification and inspection are separate steps.",
            table(
                "Workflow|Status accuracy|Missed follow-up identification|Reconciliation|Due uninspected",
                [
                    [w]
                    + [
                        cell(avg("Moderate", w, k), col)
                        for k, col in [
                            ("correct", teal),
                            ("missed", amber),
                            ("matched", teal),
                            ("left", navy),
                        ]
                    ]
                    for w in arms
                ],
            ),
        ),
    )

    def duo(k, second, tag, color, maxval):
        body = f'<div class="key"><span><i style="background:{navy}"></i>Moderate</span><span><i style="background:{color}"></i>{tag}</span></div>'
        for w in arms:
            body += f'<div class="duo"><span>{w}</span>'
            for scenario, c in [("Moderate", navy), (second, color)]:
                v = avg(scenario, w, k)
                body += track(v / maxval, c) + f"<b>{v:.2%}</b>"
            body += "</div>"
        return body

    a += layout(
        290,
        article(
            "Sync outage  /  Missed follow-up identification",
            f'<b style="color:{red}">ReferralDesk misses rise from {avg("Moderate", "ReferralDesk", "missed"):.2%} to {avg("Outage", "ReferralDesk", "missed"):.2%} offline.</b> Scale 0–25%.',
            duo("missed", "Outage", "Integration offline", red, 0.25),
        ),
        article(
            "Staff capacity  /  Due uninspected",
            "Fixed comparison. 60 vs 15 inspection slots. Scale 0–100%.",
            duo("left", "Limited", "Limited capacity", amber, 1),
        ),
    )
    body = '<div class="gaps">'
    for title, k in [
        ("Status accuracy", "Status Gap"),
        ("Missed follow-up identification", "Miss Gap"),
        ("Reconciliation", "Reconciliation Gap"),
    ]:
        v = r.loc[(r.Scenario == "Moderate") & (r.Workflow == "ReferralDesk"), k] * 100
        half = 2.04523 * stdev(v) / sqrt(30)
        body += f"<div>{title}<b>{mean(v):+.2f} pp<span>{mean(v) - half:+.2f} to {mean(v) + half:+.2f}</span></b></div>"
    a += layout(
        160,
        article(
            "ReferralDesk minus Enhanced Excel",
            "Moderate scenario. Paired mean differences and approximate 95% confidence intervals in percentage points.",
            body + "</div>",
        ),
    )
    return a + finish(
        "Assumptions are hypothetical. No patient contact or clinical outcomes were measured."
    )


def check_labels(page, name):
    # Compare rendered text in display order, including repeated columns and conditional symbols.
    workload, quality, _ = tables
    if name == "executive":
        rows = page.locator("tbody tr").evaluate_all(
            "rows=>rows.map(r=>Array.from(r.cells,c=>c.innerText.trim()))"
        )
        wanted = [
            ["Clinic " + w[0], w[1], w[2], w[4], w[5], w[6], q[1]]
            for w, q in zip(workload[1:-1], quality[1:-1])
        ]
        if rows != wanted:
            raise ValueError(("Executive labels", rows, wanted))
    if name == "operations":
        rows = page.locator("tbody tr, .band:not(.bandhead)").evaluate_all(
            "rows=>rows.map(r=>r.innerText.trim().split(/\\s+/).join(' '))"
        )
        wanted = []
        for w in workload[1:-1]:
            marker = "▲ " if float(w[5][:-1]) > float(workload[-1][5][:-1]) else ""
            wanted.append(f"Clinic {w[0]} {w[2]} {w[3]} {w[4]} {marker}{w[5]} {w[6]}")
        wanted += [f"Clinic {w[0]} {w[8][:-2]} {w[9]}" for w in workload[1:-1]]
        wanted += [f"Clinic {q[0]} {q[2]} {q[3]} {q[4]}" for q in quality[1:-1]]
        wanted += [
            f"Clinic {w[0]} {w[7]} {q[5]} {q[6]}"
            for w, q in zip(workload[1:-1], quality[1:-1])
        ]
        if rows != wanted:
            raise ValueError(("Operations labels", rows, wanted))


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    page = b.new_page(viewport={"width": 1440, "height": 960}, offline=True)
    for name, fn in [
        ("executive", snapshot),
        ("operations", operations),
        ("evaluation", study),
    ]:
        page.set_content(fn())
        overflow = page.evaluate(
            "Array.from(document.querySelectorAll('article,header,footer,body,section')).filter(e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1).map(e=>[e.className,e.tagName,e.scrollWidth,e.clientWidth,e.scrollHeight,e.clientHeight])"
        )
        if overflow:
            raise ValueError((name, overflow))
        check_labels(page, name)
        page.screenshot(path=DOCS / (name + ".png"))
    b.close()
