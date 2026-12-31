"""Small, escaped HTML displays. Widgets and interaction live in app.py."""

from html import escape

from operations import BANDS, STATUSES

COLORS = ("#167f76", "#4875ac", "#8ab6b0", "#94a2b3")


def fmt(value):
    return escape(str(value if value is not None and value != "" else "—"))


def percent(n, d):
    return f"{100 * n / d:.1f}%" if d else "—"


def facts(title, pairs):
    fields = "".join(f"<div><small>{fmt(k)}</small>{fmt(v)}</div>" for k, v in pairs)
    return (
        f'<section class="desk-panel"><div class="desk-heading">{fmt(title)}</div>'
        f'<div class="desk-facts">{fields}</div></section>'
    )


def summary(items):
    return (
        '<div class="desk-summary">'
        + "".join(
            f'<div><strong>{fmt(name)}</strong><b style="color:{color}">{n:,}</b><small>{fmt(caption)}</small></div>'
            for name, n, caption, color in items
        )
        + "</div>"
    )


def dashboard(t, clinics):
    total = t["total"]
    metrics = summary(
        [
            ("Total referrals", total, "All statuses", "var(--ink)"),
            ("Pending", t["pending"], percent(t["pending"], total) + " of referrals", "var(--teal)"),
            ("Overdue", t["overdue"], f"{t['today']:,} more due today", "var(--red)"),
            ("Quality flags", t["flagged"], "Distinct referrals", "var(--ink)"),
        ]
    )
    bar, legend = "", ""
    for status, color in zip(STATUSES, COLORS):
        n = t[status.lower()]
        if n:
            bar += f'<span style="background:{color};flex:{n}"></span>'
        legend += (
            f'<div class="desk-line"><i style="background:{color}"></i><span>{status}</span>'
            f"<b>{n:,}</b><small>{percent(n, total)}</small></div>"
        )
    ages = ""
    peak = max(1, *(t[f"age{i}"] for i in range(len(BANDS))))
    for i, label in enumerate(BANDS):
        n = t[f"age{i}"]
        if i == 4 and not n:
            continue
        ages += (
            f'<div class="desk-line age-line"><label>{label}</label>'
            f'<span><em style="width:{n / peak * 100:.3f}%"></em></span>'
            f"<b>{n:,}</b><small>{percent(n, total)}</small></div>"
        )
    charts = f"""
    <div class="desk-pair">
      <section class="desk-panel"><div class="desk-heading">Referral status</div>
      <div class="desk-muted">Share of current referrals</div>
      <div class="desk-strip">{bar}</div>{legend}</section>
      <section class="desk-panel"><div class="desk-heading">Referral age</div>
      <div class="desk-muted">Calendar days since creation</div>
      <div style="margin-top:11px">{ages}</div></section>
    </div>"""
    rows = ""
    for clinic, c in clinics.items():
        rows += (
            f"<tr><td>{fmt(clinic.replace('_', ' '))}</td><td>{c['total']:,}</td>"
            f"<td>{c['pending']:,}</td><td>{c['overdue']:,}</td><td>{c['today']:,}</td>"
            f"<td>{c['flagged']:,}</td><td>{c['documents']:,}</td><td>{c['duplicates']:,}</td></tr>"
        )
    table = f"""<section class="desk-panel"><div class="desk-heading">Clinic comparison</div>
    <div class="desk-scroll"><table class="desk-table"><thead><tr><th>Clinic</th><th>Total</th>
    <th>Pending</th><th>Overdue</th><th>Due today</th><th>Flagged</th>
    <th>Missing docs</th><th>Possible duplicates</th></tr></thead><tbody>{rows}</tbody></table></div></section>"""
    return metrics, charts, table
