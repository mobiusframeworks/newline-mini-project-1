"""STEP 6: Iteration helpers (you make the prompt edits; this tells you where and records why).

Phase A, judge calibration (do this first):
    python -m pipeline.step6_iterate calibrate --run baseline --judge j1_baseline
  -> agreement per dimension, the worst one, and every human/judge disagreement on it
     (your note + the judge's reasoning) so you can see WHY they disagree.
  Then add a new judge version in prompts/judge_prompts.py, re-run Step 4 + 5 with it,
  and repeat until every dimension is >= 80%.

Phase B, generator correction (only once the judge is calibrated):
    python -m pipeline.step6_iterate diagnose --run baseline --judge j2_...
  -> segments ranked by overall pass rate, the worst segment x worst dimension, and the judge's
     reasons for those failures. Then add a new generator version in prompts/generator_prompts.py
     and re-run Steps 1-5 under a new run name (Step 5 with --baseline-run baseline).

Record every change (generator OR judge):
    python -m pipeline.step6_iterate log --phase A --title "..." --change "..." \
        --hypothesis "..." --decision Keep --next "..." --run baseline --judge j2_...
  -> appends a structured entry with the metrics pulled from Step 5 to ITERATION_LOG.md
"""

import argparse
import json
import sys
from datetime import date

from pipeline import config
from pipeline.step5_analyze import DIM_LABELS
from pipeline.utils import read_jsonl

LOG_PATH = config.ROOT / "ITERATION_LOG.md"


def _metrics(run: str, judge: str) -> dict:
    p = config.DATA_DIR / run / f"step5_metrics_{judge}.json"
    if not p.exists():
        sys.exit(f"Missing {p}. Run: python -m pipeline.step5_analyze --run {run} --judge {judge}")
    return json.loads(p.read_text())


def _traces(run: str, judge: str) -> list[dict]:
    return read_jsonl(config.DATA_DIR / run / f"trace_records_{judge}.jsonl")


def calibrate(run: str, judge: str) -> None:
    m = _metrics(run, judge)
    ag = m["agreement"]
    if not ag["n"]:
        sys.exit("No human labels yet. Run Step 3 first.")
    print(f"Human vs judge agreement ({judge}, n={ag['n']}):")
    for d in config.DIMENSIONS:
        print(f"  {DIM_LABELS[d]:<16} {ag[d]:>5.0%}  {'OK' if ag[d] >= .8 else 'BELOW 80%'}")
    worst = min(config.DIMENSIONS, key=lambda d: ag[d])
    if ag[worst] >= .8:
        print("\nAll dimensions >= 80%: the judge is calibrated. Phase A done, move on to Phase B (diagnose).")
        return
    print(f"\nWorst: {DIM_LABELS[worst]} at {ag[worst]:.0%}. Disagreements:")
    for t in _traces(run, judge):
        if t["agreement"] and t["agreement"][worst] == "mismatch":
            h, j = t["human"][worst], t["llm_judge"][worst]
            print(f"\n- {t['trace_id']} ({t['category']}): human={'PASS' if h else 'FAIL'}, "
                  f"judge={'PASS' if j else 'FAIL'}  -> judge is too {'strict' if h > j else 'lenient'}")
            if t["human"].get("note"):
                print(f"  your note: {t['human']['note']}")
            if t["llm_judge"].get("reasoning"):
                print(f"  judge said: {t['llm_judge']['reasoning'][worst]}")
    print("\nIf most mismatches lean the same way (too strict / too lenient), tighten or loosen that rule "
          "in a NEW judge prompt version and add 1-2 pass/fail examples taken from these items.")


def diagnose(run: str, judge: str) -> None:
    m = _metrics(run, judge)
    if m["agreement"]["n"] and min(m["agreement"][d] for d in config.DIMENSIONS) < .8:
        print("WARNING: judge agreement is below 80% on some dimension. Finish Phase A first.\n")
    print(f"Overall pass (LLM): {m['llm_judge']['overall']:.0%}, failure rate {m['overall_failure_rate_llm']:.0%}")
    print("Segments, worst first:")
    for s in m["segment_ranking"]:
        print(f"  {s['segment']:<22} overall {s['overall_pass']:>5.0%}   worst: "
              f"{DIM_LABELS[s['worst_dimension']]} {s['worst_dimension_pass']:.0%}  (n={s['n']})")
    fails = {d: sum(1 for t in _traces(run, judge) if t["llm_judge"] and t["llm_judge"][d] == 0)
             for d in config.DIMENSIONS}
    print("Failures per dimension (all segments):", {DIM_LABELS[d]: n for d, n in fails.items()})
    top = m["segment_ranking"][0]
    seg, dim = top["segment"], top["worst_dimension"]
    print(f"\nTarget: {seg} x {DIM_LABELS[dim]}. Judge reasons for those failures:")
    for t in _traces(run, judge):
        if t["category"] == seg and t["llm_judge"] and t["llm_judge"][dim] == 0:
            print(f"  - {t['trace_id']}: {(t['llm_judge'].get('reasoning') or {}).get(dim, '')}")
    print("\nWrite ONE targeted change to the generator prompt that addresses these reasons. "
          "If the cause isn't clear from them, stop and look at the items before guessing.")


def log(a: argparse.Namespace) -> None:
    m = _metrics(a.run, a.judge)
    ag = m["agreement"]
    min_ag = min((ag[d], d) for d in config.DIMENSIONS) if ag["n"] else None
    n = sum(1 for line in LOG_PATH.read_text().splitlines() if line.startswith("### Iteration ")) + 1 \
        if LOG_PATH.exists() else 1
    lines = [
        f"\n### Iteration {n}: {a.title}",
        f"- **Date**: {date.today().isoformat()}",
        f"- **Phase**: {a.phase}",
        f"- **Generator prompt**: {m['generator_prompt_version']} | **Judge prompt**: {m['judge_prompt_version']} "
        f"| **Run**: {a.run}",
        f"- **Change**: {a.change}",
        f"- **Hypothesis**: {a.hypothesis}",
        f"- **Result**: overall failure rate (LLM judge) {m['overall_failure_rate_llm']:.0%}; "
        + (f"min human/LLM agreement {min_ag[0]:.0%} ({DIM_LABELS[min_ag[1]]}); " if min_ag else "")
        + "per-dim pass: " + ", ".join(f"{DIM_LABELS[d].split()[0]} {m['llm_judge'][d]:.0%}" for d in config.DIMENSIONS)
        + (f"; agreement: " + ", ".join(f"{DIM_LABELS[d].split()[0]} {ag[d]:.0%}" for d in config.DIMENSIONS)
           if ag["n"] else ""),
        f"- **Decision**: {a.decision}",
        f"- **Next step**: {a.next}",
    ]
    if not LOG_PATH.exists():
        LOG_PATH.write_text("# Iteration Log\n\nOne entry per prompt change (generator or judge). "
                            "Generated with `python -m pipeline.step6_iterate log`.\n")
    with LOG_PATH.open("a") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Logged iteration {n} -> {LOG_PATH.name}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("calibrate", "diagnose"):
        sp = sub.add_parser(name)
        sp.add_argument("--run", required=True)
        sp.add_argument("--judge", required=True)
    lp = sub.add_parser("log")
    lp.add_argument("--phase", required=True, choices=["Baseline", "A", "B"])
    for f in ("title", "change", "hypothesis", "decision", "next", "run", "judge"):
        lp.add_argument(f"--{f}", required=True)
    a = p.parse_args()
    if a.cmd == "calibrate":
        calibrate(a.run, a.judge)
    elif a.cmd == "diagnose":
        diagnose(a.run, a.judge)
    else:
        log(a)
