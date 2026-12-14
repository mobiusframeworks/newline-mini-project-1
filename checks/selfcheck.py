"""Offline check that the pipeline works. No API key, no cost, and your data/ folder is not touched.

1. Gate accepts every "good" example and rejects every "bad" one for the intended reason.
2. Steps 1-6 run end to end with a fake model, including one failed call.
3. Step 1 refuses to overwrite an existing run.

Examples live in checks/examples.json: replace them when you change domain. Each "bad" entry is the set of
fields that breaks the first good example.
The numbers printed by the fake run are random. They are NOT results.

Usage:
    python -m checks.selfcheck
"""

import argparse
import builtins
import contextlib
import io
import json
import random
import tempfile
from pathlib import Path

from pipeline import config, step1_generate, step2_quality_gate, step3_human_label, step4_llm_judge
from pipeline import step5_analyze, step6_iterate
from pipeline.schemas import GeneratedQA

EXAMPLES = json.loads((Path(__file__).parent / "examples.json").read_text(encoding="utf-8"))


def ok(name: str, passed: bool, detail: str = "") -> None:
    print(f"{'PASS' if passed else 'FAIL'}  {name}{'  ' + detail if detail else ''}")
    if not passed:
        raise SystemExit(1)


def failed_checks(item: dict) -> list[str]:
    return [k for k, c in step2_quality_gate.check_item({"status": "ok", "item": item}).items() if not c["pass"]]


class FakeClient:
    """Stands in for the Instructor client: returns good examples, and random judge verdicts."""

    def __init__(self):
        self.chat = self.completions = self
        self.rng, self.calls = random.Random(1), 0

    def create_with_completion(self, response_model, messages, **_):
        self.calls += 1
        if response_model is GeneratedQA:
            if self.calls == 3:
                raise ValueError("simulated malformed response")
            item = dict(random.Random(self.calls).choice(EXAMPLES["good"]))
            item["question"] = f"{self.rng.getrandbits(160):x} {item['question'][:40]}"  # unique, so dedup keeps it
            return GeneratedQA(**item), "fake"
        return response_model(**{d: {"reasoning": "fake", "passed": self.rng.random() > .1}
                                 for d in config.DIMENSIONS}), "fake"


def end_to_end(tmp: Path) -> None:
    config.DATA_DIR, config.VIZ_DIR, config.REQUEST_DELAY_SECONDS = tmp / "data", tmp / "viz", 0
    step6_iterate.LOG_PATH = tmp / "ITERATION_LOG.md"
    for step in (step1_generate, step4_llm_judge):
        step.get_client = lambda model: FakeClient()
    rng = random.Random(2)
    builtins.input = lambda prompt="": "" if "note" in prompt else ("y" if rng.random() > .1 else "n")
    version, judge = next(iter(step1_generate.GENERATOR_PROMPTS)), "j1_baseline"
    for run in ("baseline", "corrected"):
        step1_generate.run(run, version, 12, 42)
        step2_quality_gate.run(run)
        step3_human_label.run(run, 20, 7)
        step4_llm_judge.run(run, judge)
    step5_analyze.run("baseline", judge, None)
    step5_analyze.run("corrected", judge, "baseline")
    step6_iterate.calibrate("baseline", judge)
    step6_iterate.diagnose("baseline", judge)
    step6_iterate.log(argparse.Namespace(phase="Baseline", title="t", change="c", hypothesis="h", decision="d",
                                         next="n", run="baseline", judge=judge))


def main() -> None:
    for i, item in enumerate(EXAMPLES["good"], 1):
        ok(f"gate accepts good example {i}", not failed_checks(item), str(failed_checks(item) or ""))
    for check, change in EXAMPLES["bad"].items():
        got = failed_checks(EXAMPLES["good"][0] | change)
        ok(f"gate rejects bad example: {check}", got == [check], f"got {got}" if got != [check] else "")

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        with contextlib.redirect_stdout(io.StringIO()):
            end_to_end(tmp)
        report = json.loads((tmp / "data/baseline/step2_report.json").read_text())
        metrics = json.loads((tmp / "data/baseline/step5_metrics_j1_baseline.json").read_text())
        ok("steps 1-6 run end to end", True)
        ok("a failed call is logged, not fatal", report["drops_per_check"] == {"generation": 1})
        ok("all 5 categories reach the minimum share", report["batch_verdict"] == "PASS")
        ok("20 human labels, every gated item judged",
           metrics["n_human_labeled"] == 20 and metrics["n_judged"] == report["cleared_gate"])
        charts = {p.name.split("_baseline")[0] for p in (tmp / "viz").glob("*.png")}
        ok("all required charts saved", {"category_distribution", "segment_heatmap", "agreement",
                                         "before_after_per_dimension.png", "per_dim_pass_rate_before_after.png"} <= charts)
        ok("before/after report saved", (tmp / "data/corrected/before_after_j1_baseline.json").exists())
        ok("iteration log written", "### Iteration 1" in step6_iterate.LOG_PATH.read_text())
        before = (tmp / "data/baseline/step1_generated.jsonl").read_text()
        try:
            step1_generate.run("baseline", "v1_baseline", 1, 1)
            refused = False
        except SystemExit:
            refused = True
        ok("Step 1 refuses to overwrite a run",
           refused and before == (tmp / "data/baseline/step1_generated.jsonl").read_text())
    print("\nAll checks passed. The pipeline works; this says nothing about quality until a real model runs.")


if __name__ == "__main__":
    main()
