"""Recompute controls from exported observations and draw the comparison figures."""

from pathlib import Path
import sys
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ARMS = ["Basic", "Enhanced", "Central"]
COLORS = ["#8D4B20", "#3362A1", "#00766C"]
ORDER = "Reference Low Moderate High Volume Delayed Concurrent Outage Limited Offline NoSkip NoTypo".split()


def validate(path):
    runs, summary, clinics, pairs = [
        pd.read_csv(path / (x + ".csv"))
        for x in ["runs", "summary", "clinics", "pairs"]
    ]
    keys = ["scenario", "seed", "workflow"]
    assert len(runs) == 1080 and not runs.duplicated(keys).any()
    assert runs.groupby(keys[:2]).input_sha256.nunique().eq(1).all()
    assert len(clinics) == 4320 and not clinics.duplicated(keys + ["clinic"]).any()
    for col in ["records", "correct", "due", "missed", "uninspected"]:
        assert (
            clinics.groupby(keys)[col]
            .sum()
            .equals(runs.set_index(keys)[col].sort_index())
        )
    assert np.allclose(runs.correct / runs.records, runs.status_rate)
    assert np.allclose(runs.missed / runs.due, runs.miss_rate)
    assert (runs.uninspected >= runs.missed).all()
    assert len(pairs) == 200 and not pairs.duplicated(["seed", "rule"]).any()
    assert np.allclose(2 * pairs.tp / (2 * pairs.tp + pairs.fp + pairs.fn), pairs.f1)
    assert (pairs.tp + pairs.fn == 60).all()
    index = runs.set_index(keys).sort_index()
    for r in summary.itertuples():
        group = index.loc[r.scenario][r.metric].unstack()
        base = group[r.workflow]
        x = base if r.contrast == "level" else group.Central - base
        assert x.count() == r.n
        assert np.allclose(
            [r.mean, r.median, r.sd], [x.mean(), x.median(), x.std()], atol=1e-10
        )
        width = 2.04523 * x.std() / np.sqrt(r.n)
        assert np.allclose(
            [r.lower, r.upper], [x.mean() - width, x.mean() + width], atol=1e-10
        )
        if r.contrast != "level" and base.mean():
            assert np.isclose(r.relative, x.mean() / base.mean())
    return runs, summary, clinics, pairs


def make(path):
    runs, summary, clinics, pairs = validate(path)
    avg = runs.groupby(["scenario", "workflow"]).mean(numeric_only=True)
    test = pairs[pairs.split == "test"].groupby("rule").mean(numeric_only=True)
    choices = ["W0", "W1", "W3", "W7"] + [x for x in test.index if x.startswith("S")]
    test = test.loc[choices]
    lines = [
        "# Controlled workflow comparison",
        "",
        "Mean percentages across 30 paired synthetic runs per condition. Missed means due but absent from the queue. Uninspected includes missed. Each cell gives Basic / Enhanced / Central.",
        "",
        "| Condition | Correct status | Missed | Uninspected |",
        "|---|---:|---:|---:|",
    ]
    for scenario in ORDER:
        cells = [
            " / ".join(f"{avg.loc[(scenario, w), k] * 100:.2f}" for w in ARMS)
            for k in ("status_rate", "miss_rate", "uninspected_rate")
        ]
        lines.append("| " + scenario + " | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Moderate condition",
        "",
        "Rates are percentages. Other entries are counts per batch or measured durations.",
        "",
        "| Measure | Basic | Enhanced | Central |",
        "|---|---:|---:|---:|",
    ]
    for m in "stale_rate reconciliation missing_recall precision recall audit delay actions interventions quality_open followup_open false_alerts".split():
        rate = (
            m
            in "stale_rate reconciliation missing_recall precision recall audit".split()
        )
        vals = [avg.loc[("Moderate", arm), m] * (100 if rate else 1) for arm in ARMS]
        lines.append(
            "| "
            + m
            + (" (%)" if rate else " (hours)" if m == "delay" else "")
            + " | "
            + " | ".join(f"{v:.3f}" for v in vals)
            + " |"
        )
    lines += [
        "",
        "## Held-out pair results",
        "",
        "Mean per 1,200 referrals. W is a day window, S a score threshold. Percentages average run-level ratios.",
        "",
        "| Rule | Precision % | Recall % | F1 % | FP | FN | Reviews |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, r in test.iterrows():
        lines.append(
            f"| {label} | {100 * r.precision:.2f} | {100 * r.recall:.2f} | {100 * r.f1:.2f} | {r.fp:.2f} | {r.fn:.2f} | {r.reviews:.2f} |"
        )
    lines += ["", "[Metric definitions and assumptions](MILESTONE_5.md)"]
    report = "\n".join(lines) + "\n"
    (path / "WORKFLOW_COMPARISON.md").write_text(report)
    ref = Path(__file__).resolve().parents[1] / "docs/WORKFLOW_COMPARISON.md"
    if ref.exists():
        assert ref.read_text() == report, "Published results differ"
    plt.rcParams.update(
        {
            "font.size": 10,
            "text.color": "#173650",
            "axes.labelcolor": "#173650",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#B4C4CF",
            "xtick.color": "#395064",
            "ytick.color": "#395064",
        }
    )

    def finish(fig, name, title, note):
        fig.suptitle(title, x=0.035, y=0.975, ha="left", weight="bold", fontsize=17)
        fig.text(
            0.035,
            0.025,
            "SYNTHETIC   /   30 PAIRED RUNS     •     " + note,
            fontsize=9,
            color="#456077",
        )
        for fmt in ["png", "svg"]:
            fig.savefig(path / (name + "." + fmt), dpi=160, facecolor="white")
        plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(13, 6))
    fig.subplots_adjust(left=0.1, right=0.98, top=0.75, bottom=0.14, wspace=0.3)
    for j, (ax, k, title) in enumerate(
        zip(
            axes,
            ["status_rate", "miss_rate", "uninspected_rate"],
            ["Incorrect status", "Due but unidentified", "Due but uninspected"],
        )
    ):
        for i, w in enumerate(ARMS):
            v = avg.loc[ORDER[:10]].xs(w, level=1)[k].reindex(ORDER[:10])
            ax.scatter(
                (1 - v if j == 0 else v) * 100,
                np.arange(10) + (i - 1) * 0.19,
                c=COLORS[i],
                marker=["o", "s", "D"][i],
                s=28,
                label=w,
            )
        ax.set_yticks(range(10), ORDER[:10] if not j else [""] * 10)
        ax.invert_yaxis()
        ax.set_title(title, loc="left", weight="bold")
        ax.xaxis.set_major_formatter(PercentFormatter(100, 0))
        ax.grid(axis="x", alpha=0.22)
        ax.set_xlim(-1, [30, 32, 100][j])
    axes[0].legend(
        ncol=3, loc="lower left", bbox_to_anchor=(-0.04, 1.10), frameon=False
    )
    finish(
        fig,
        "comparison",
        "A reliable queue still needs staff to inspect it",
        "Mean share of all referrals (left) or truly due referrals (middle and right). Scales differ.",
    )
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    fig.subplots_adjust(left=0.065, right=0.985, top=0.78, bottom=0.2, wspace=0.34)
    for i, w in enumerate(ARMS):
        v = runs.query("scenario=='Moderate' and workflow==@w").status_rate
        axes[0].scatter(
            np.arange(30),
            100 * (1 - v),
            s=22,
            color=COLORS[i],
            marker=["o", "s", "D"][i],
            label=w,
        )
        labels = ["Moderate", "Volume", "Limited"]
        axes[1].bar(
            np.arange(3) + 0.24 * (i - 1),
            [avg.loc[(s, w), "quality_open"] for s in labels],
            width=0.23,
            color=COLORS[i],
        )
    axes[0].set(xlabel="Run index", ylabel="Incorrect status (%)")
    axes[0].legend(frameon=False, fontsize=9)
    axes[1].set_xticks(range(3), labels)
    axes[1].set_ylabel("Flagged referrals awaiting inspection")
    effects = ["Outage", "High", "Low", "NoSkip", "NoTypo"]
    gap = avg.status_rate.unstack()
    delta = (gap.Central - gap.Enhanced) * 100
    changes = delta.loc[effects] - delta.Moderate
    axes[2].barh(
        effects, changes, color=["#8D4B20" if v < 0 else "#00766C" for v in changes]
    )
    axes[2].axvline(0, color="#35485A", lw=0.8)
    axes[2].set_xlabel("Change in gap (percentage points)")
    for ax, t in zip(
        axes, ["Moderate errors by run", "Open quality work", "Status gap vs. moderate"]
    ):
        ax.set_title(t, loc="left", weight="bold")
    finish(
        fig,
        "sensitivity",
        "Workload and the effect of changing one assumption",
        "Gap = central minus enhanced accuracy. NoSkip removes omissions. NoTypo removes transcription errors.",
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.76, bottom=0.18, wspace=0.25)
    x = np.arange(5)
    for j, k in enumerate(["precision", "recall", "f1"]):
        axes[0].plot(
            x,
            100 * test[k],
            marker=["o", "s", "D"][j],
            color=COLORS[j],
            label=k.title(),
        )
    axes[0].legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(-0.03, 1))
    axes[0].set_ylim(0, 100)
    axes[0].yaxis.set_major_formatter(PercentFormatter())
    axes[1].bar(x, test.tp, color=COLORS[2], label="True positives")
    axes[1].bar(x, test.fp, bottom=test.tp, color=COLORS[0], label="False positives")
    axes[1].legend(ncol=2, frameon=False, loc="lower left", bbox_to_anchor=(-0.03, 1))
    axes[1].set_ylabel("Mean pairs flagged")
    for ax in axes:
        ax.set_xticks(x, ["Exact", "1 day", "3 days", "7 days", "Weighted"])
    finish(
        fig,
        "matching",
        "Finding more repeats adds review work",
        "Held-out samples of 1,200 referrals with 60 true pairs each. Weighted threshold chosen on separate data.",
    )


if __name__ == "__main__":
    make(Path(sys.argv[1]))
