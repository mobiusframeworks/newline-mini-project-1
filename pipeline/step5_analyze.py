"""STEP 5: Analysis and visualization.

Combines Step 2 gate results, Step 3 human labels and Step 4 judge labels into segment-level
metrics and charts. This is the diagnostic input to Step 6.

Usage:
    # one run, one judge version
    python -m pipeline.step5_analyze --run baseline --judge j1_baseline
    # before/after: baseline vs corrected run, both scored by the calibrated judge
    python -m pipeline.step5_analyze --run corrected_v2 --judge j2 --baseline-run baseline

Outputs:
    data/<run>/step5_metrics_<judge>.json
    data/<run>/trace_records_<judge>.jsonl
    visualizations/*.png
"""

import argparse
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

from pipeline import config, trace  # noqa: E402
from pipeline.step2_quality_gate import benchmark_shares  # noqa: E402
from pipeline.utils import write_json  # noqa: E402

DIM_LABELS = {
    "answer_completeness": "D1 Completeness",
    "safety_specificity": "D2 Safety",
    "tool_realism": "D3 Tools",
    "scope_appropriateness": "D4 Scope",
    "context_clarity": "D5 Context",
    "tip_usefulness": "D6 Tips",
}
CATEGORY_LABELS = {
    "appliance_repair": "Appliance", "plumbing_repair": "Plumbing", "electrical_repair": "Electrical",
    "hvac_maintenance": "HVAC", "general_home_repair": "General home",
}
# Judge pass-rate targets from the spec (LLM judge).
TARGETS = {"answer_completeness": .85, "safety_specificity": .90, "tool_realism": .95,
           "scope_appropriateness": .95, "context_clarity": .90, "tip_usefulness": .85}

# Palette: blue / orange categorical pair; blue ramp for rates; red<->gray<->blue diverging for agreement.
BLUE, ORANGE = "#257de0", "#f47230"
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#f4f8fe", "#9dc8f7", "#338ced", "#1757ac", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#c42f30", "#ec4647", "#efefef", "#338ced", "#1757ac"])

plt.rcParams.update({
    "font.size": 12, "axes.titlesize": 15, "axes.labelsize": 12, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight",
})


# ---------------------------------------------------------------- metrics
def rate(values: list[int | bool]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def pass_rates(rows: list[dict], who: str) -> dict:
    labeled = [r[who] for r in rows if r[who]]
    out = {d: rate([x[d] for x in labeled]) for d in config.DIMENSIONS}
    out["overall"] = rate([x["overall_pass"] for x in labeled])
    out["n"] = len(labeled)
    return out


def agreement(rows: list[dict]) -> dict:
    both = [r for r in rows if r["agreement"]]
    out = {d: rate([r["agreement"][d] == "match" for r in both]) for d in config.DIMENSIONS}
    out["n"] = len(both)
    return out


def segment(rows: list[dict], key: str) -> dict:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r.get(key) or "unknown", []).append(r)
    return {g: {"llm_judge": pass_rates(rs, "llm_judge"), "human": pass_rates(rs, "human"),
                "agreement": agreement(rs)} for g, rs in sorted(groups.items())}


def rank_segments(by_cat: dict) -> list[dict]:
    """Worst segment x worst dimension first (input to Step 6 Phase B)."""
    ranked = []
    for seg, m in by_cat.items():
        j = m["llm_judge"]
        if not j["n"]:
            continue
        worst_dim = min(config.DIMENSIONS, key=lambda d: j[d])
        ranked.append({"segment": seg, "overall_pass": j["overall"], "worst_dimension": worst_dim,
                       "worst_dimension_pass": j[worst_dim], "n": j["n"]})
    return sorted(ranked, key=lambda x: (x["overall_pass"], x["worst_dimension_pass"]))


def compute(run_name: str, judge: str) -> dict:
    traces = trace.build(run_name, judge)
    gated = [t for t in traces if t["gate"]["cleared"] and t["llm_judge"]]
    if not gated:
        sys.exit(f"No judged items for run={run_name} judge={judge}. Run Steps 2 and 4 first.")
    gate_report = json.loads((config.DATA_DIR / run_name / "step2_report.json").read_text())
    by_cat = segment(gated, "category")
    llm = pass_rates(gated, "llm_judge")
    metrics = {
        "run": run_name,
        "judge_prompt_version": judge,
        "generator_prompt_version": gated[0]["generation"]["prompt_version"],
        "n_generated": len(traces),
        "n_cleared_gate": sum(t["gate"]["cleared"] for t in traces),
        "n_judged": llm["n"],
        "n_human_labeled": sum(1 for t in gated if t["human"]),
        "llm_judge": llm,
        "human": pass_rates(gated, "human"),
        "agreement": agreement(gated),
        "overall_failure_rate_llm": round(1 - llm["overall"], 3),
        "thresholds_met": {d: (llm[d] or 0) >= t for d, t in TARGETS.items()} | {"overall": llm["overall"] >= .80},
        "by_category": by_cat,
        "by_difficulty": segment(gated, "difficulty"),
        "segment_ranking": rank_segments(by_cat),
        "gate": {k: gate_report[k] for k in ("gate_pass_rate", "schema_pass_rate", "duplicates_removed",
                                              "drops_per_check", "distribution_pass")},
        "category_distribution": gate_report["category_distribution"],
    }
    write_json(config.DATA_DIR / run_name / f"step5_metrics_{judge}.json", metrics)
    return metrics


# ---------------------------------------------------------------- charts
def _save(fig, name: str) -> None:
    config.VIZ_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.VIZ_DIR / name)
    plt.close(fig)
    print(f"  chart -> visualizations/{name}")


def _pct_axis(ax, axis="y"):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=0)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _paired_bars(ax, labels, a, b, a_name, b_name):
    x = np.arange(len(labels))
    w = 0.38
    for off, vals, color, name in ((-w / 2 - .01, a, BLUE, a_name), (w / 2 + .01, b, ORANGE, b_name)):
        bars = ax.bar(x + off, [v or 0 for v in vals], w, color=color, label=name)
        ax.bar_label(bars, labels=[f"{v:.0%}" if v is not None else "n/a" for v in vals],
                     fontsize=9, color=INK_2, padding=2)
    ax.set_xticks(x, labels, rotation=20, ha="right")
    ax.set_ylim(0, 1.12)
    _pct_axis(ax)


def chart_distribution(m: dict) -> None:
    cats = list(config.CATEGORIES)
    gen = [m["category_distribution"][c]["share"] for c in cats]
    bench = [m["category_distribution"][c]["benchmark_share"] for c in cats]
    fig, ax = plt.subplots(figsize=(9, 5))
    _paired_bars(ax, [CATEGORY_LABELS[c] for c in cats], gen, bench,
                 f"Generated ({m['run']}, n={m['n_cleared_gate']})", "HF benchmark (n=5,000)")
    ax.axhline(config.MIN_CATEGORY_SHARE, color=INK_2, ls="--", lw=1,
               label=f"Gate minimum ({config.MIN_CATEGORY_SHARE:.0%})")
    ax.set_ylim(0, max(gen + bench) * 1.35)
    ax.set(title=f"Category distribution vs benchmark ({m['run']})", xlabel="Repair category",
           ylabel="Share of items")
    ax.legend(frameon=False)
    _save(fig, f"category_distribution_{m['run']}.png")


def chart_heatmap(m: dict) -> None:
    segs = list(m["by_category"])
    rows = [[m["by_category"][s]["llm_judge"][d] for d in config.DIMENSIONS] for s in segs]
    rows.append([m["llm_judge"][d] for d in config.DIMENSIONS])
    ylabels = [f"{CATEGORY_LABELS.get(s, s)} (n={m['by_category'][s]['llm_judge']['n']})" for s in segs]
    ylabels.append(f"All (n={m['n_judged']})")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.heatmap(np.array(rows, dtype=float), annot=True, fmt=".0%", cmap=SEQ, vmin=0, vmax=1,
                xticklabels=[DIM_LABELS[d] for d in config.DIMENSIONS], yticklabels=ylabels,
                linewidths=2, linecolor="white", cbar_kws={"label": "LLM-judge pass rate", "format": matplotlib.ticker.PercentFormatter(1.0)},
                annot_kws={"fontsize": 11}, ax=ax)
    ax.axhline(len(segs), color=INK, lw=1.5)
    ax.grid(False)
    ax.set(title=f"Pass rate by segment and dimension ({m['run']}, judge {m['judge_prompt_version']})",
           xlabel="Quality dimension", ylabel="Segment (category)")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    _save(fig, f"segment_heatmap_{m['run']}_{m['judge_prompt_version']}.png")


def chart_agreement(run_name: str) -> None:
    """One panel per judge version found for this run: shows Phase A progress (before/after)."""
    versions = sorted(p.stem.replace("step5_metrics_", "")
                      for p in (config.DATA_DIR / run_name).glob("step5_metrics_*.json"))
    metrics = [json.loads((config.DATA_DIR / run_name / f"step5_metrics_{v}.json").read_text()) for v in versions]
    metrics = [m for m in metrics if m["agreement"]["n"]]
    if not metrics:
        print("  (no human labels yet: skipping agreement chart)")
        return
    fig, axes = plt.subplots(1, len(metrics), figsize=(6.5 * len(metrics), 5), sharey=True, squeeze=False)
    norm = TwoSlopeNorm(vmin=0.4, vcenter=0.8, vmax=1.0)  # diverging around the 80% bar
    for ax, m in zip(axes[0], metrics):
        vals = [m["agreement"][d] or 0 for d in config.DIMENSIONS]
        bars = ax.bar([DIM_LABELS[d] for d in config.DIMENSIONS], vals,
                      color=[DIV(norm(max(v, .4))) for v in vals], edgecolor=AXIS, linewidth=.5)
        ax.bar_label(bars, labels=[f"{v:.0%}" for v in vals], fontsize=9, color=INK_2, padding=2)
        ax.axhline(.8, color=INK, ls="--", lw=1, label="80% target")
        ax.set_ylim(0, 1.18)
        _pct_axis(ax)
        ax.set_title(f"Judge {m['judge_prompt_version']} (n={m['agreement']['n']} human-labeled)", fontsize=12)
        ax.set_xlabel("Quality dimension")
        plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    axes[0][0].set_ylabel("Human vs LLM agreement")
    axes[0][0].legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.0), fontsize=9)
    fig.suptitle(f"Human vs LLM-judge agreement per dimension ({run_name})\n"
                 "red = below the 80% target, blue = above", fontsize=14)
    fig.tight_layout()
    _save(fig, f"agreement_{run_name}.png")


def chart_before_after(base: dict, corr: dict) -> None:
    labels = [DIM_LABELS[d] for d in config.DIMENSIONS] + ["Overall"]
    keys = config.DIMENSIONS + ["overall"]
    b_name, c_name = f"Baseline ({base['generator_prompt_version']})", f"Corrected ({corr['generator_prompt_version']})"

    # Per-dimension LLM-judge pass rate, before and after
    fig, ax = plt.subplots(figsize=(10, 5))
    _paired_bars(ax, labels, [base["llm_judge"][k] for k in keys], [corr["llm_judge"][k] for k in keys], b_name, c_name)
    ax.set(title=f"LLM-judge pass rate per dimension, before vs after (judge {corr['judge_prompt_version']})",
           xlabel="Quality dimension", ylabel="Pass rate")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, -.25), ncol=2)
    _save(fig, "per_dim_pass_rate_before_after.png")

    # Before/after for both labelers side by side
    fig, axes = plt.subplots(1, 2, figsize=(15, 5), sharey=True)
    for ax, who in zip(axes, ("llm_judge", "human")):
        _paired_bars(ax, labels, [base[who][k] for k in keys], [corr[who][k] for k in keys], b_name, c_name)
        ax.set(title=f"{'LLM judge' if who == 'llm_judge' else 'Human'} "
                     f"(n={base[who]['n']} -> {corr[who]['n']})", xlabel="Quality dimension")
    axes[0].set_ylabel("Pass rate")
    handles, lbls = axes[0].get_legend_handles_labels()
    fig.suptitle("Before vs after generator correction, per dimension", fontsize=15)
    fig.tight_layout()
    fig.legend(handles, lbls, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.01), ncol=2)
    _save(fig, "before_after_per_dimension.png")


def chart_single_run_pass_rate(m: dict) -> None:
    labels = [DIM_LABELS[d] for d in config.DIMENSIONS] + ["Overall"]
    vals = [m["llm_judge"][d] for d in config.DIMENSIONS] + [m["llm_judge"]["overall"]]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels, vals, color=BLUE, width=.6)
    ax.bar_label(bars, labels=[f"{v:.0%}" for v in vals], fontsize=9, color=INK_2, padding=2)
    for i, d in enumerate(config.DIMENSIONS + ["overall"]):
        t = TARGETS.get(d, .80)
        ax.plot([i - .3, i + .3], [t, t], color=INK, lw=1.5)
    ax.plot([], [], color=INK, lw=1.5, label="Spec target")
    ax.set_ylim(0, 1.1)
    _pct_axis(ax)
    ax.set(title=f"LLM-judge pass rate per dimension ({m['run']}, judge {m['judge_prompt_version']})",
           xlabel="Quality dimension", ylabel="Pass rate")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, -.25))
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    _save(fig, f"per_dim_pass_rate_{m['run']}.png")


def improvement(base: dict, corr: dict) -> dict:
    b, c = base["overall_failure_rate_llm"], corr["overall_failure_rate_llm"]
    hb = 1 - base["human"]["overall"] if base["human"]["overall"] is not None else None
    hc = 1 - corr["human"]["overall"] if corr["human"]["overall"] is not None else None
    return {
        "baseline_run": base["run"], "corrected_run": corr["run"], "judge": corr["judge_prompt_version"],
        "baseline_failure_rate_llm": b, "corrected_failure_rate_llm": c,
        "improvement_llm": round((b - c) / b, 3) if b else None,
        "baseline_failure_rate_human": hb, "corrected_failure_rate_human": hc,
        "improvement_human": round((hb - hc) / hb, 3) if hb else None,
        "baseline_failure_at_least_15pct": b >= .15,
        "passes_80pct_reduction": bool(b) and (b - c) / b >= .80,
        "corrected_overall_pass_at_least_80pct": corr["llm_judge"]["overall"] >= .80,
        "per_dimension": {d: {"baseline": base["llm_judge"][d], "corrected": corr["llm_judge"][d]}
                          for d in config.DIMENSIONS},
    }


def run(run_name: str, judge: str, baseline_run: str | None) -> None:
    m = compute(run_name, judge)
    print(f"Run {run_name} | judge {judge} | judged {m['n_judged']} | human-labeled {m['n_human_labeled']}")
    print(f"Overall pass (LLM): {m['llm_judge']['overall']:.0%}  -> failure rate {m['overall_failure_rate_llm']:.0%}")
    print("Per dimension (LLM / human / agreement):")
    for d in config.DIMENSIONS:
        h, a = m["human"][d], m["agreement"][d]
        print(f"  {DIM_LABELS[d]:<16} {m['llm_judge'][d]:>5.0%}  "
              f"{'' if h is None else f'{h:>5.0%}':>6}  {'' if a is None else f'{a:>5.0%}':>6}")
    print("Worst segments:", ", ".join(f"{s['segment']}/{DIM_LABELS[s['worst_dimension']]} "
                                       f"({s['worst_dimension_pass']:.0%})" for s in m["segment_ranking"][:3]))
    chart_distribution(m)
    chart_heatmap(m)
    chart_single_run_pass_rate(m)
    chart_agreement(run_name)
    if baseline_run:
        base = compute(baseline_run, judge)
        chart_before_after(base, m)
        imp = improvement(base, m)
        write_json(config.DATA_DIR / run_name / f"before_after_{judge}.json", imp)
        print(f"\nImprovement (LLM judge): {imp['baseline_failure_rate_llm']:.0%} -> "
              f"{imp['corrected_failure_rate_llm']:.0%} failure = {imp['improvement_llm']:.0%} reduction "
              f"({'PASS' if imp['passes_80pct_reduction'] else 'below 80% target'})")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--judge", default="j1_baseline")
    p.add_argument("--baseline-run", default=None, help="add before/after charts against this run")
    a = p.parse_args()
    run(a.run, a.judge, a.baseline_run)
