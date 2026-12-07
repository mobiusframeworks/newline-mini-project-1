"""STEP 3: Human labeling CLI.

Shows one gated item at a time and asks you pass (y) / fail (n) on each of the 6 dimensions.
You never see the LLM judge's labels here (blind labeling keeps the comparison honest).
Progress is saved after every item, so you can quit with 'q' and resume later.

Usage:
    python -m pipeline.step3_human_label --run baseline --limit 20
Keys: y = pass, n = fail, s = skip this item, q = save and quit
"""

import argparse
import random
import sys
import textwrap

from pipeline import config
from pipeline.rubric import RUBRIC
from pipeline.schemas import LabelRecord
from pipeline.utils import append_jsonl, now, read_jsonl


def show(item: dict, trace_id: str, category: str, idx: int, total: int) -> None:
    w = lambda s: textwrap.fill(s, 100, initial_indent="  ", subsequent_indent="  ")  # noqa: E731
    print("\n" + "=" * 100)
    print(f"[{idx}/{total}] {trace_id}  |  {category}")
    print("=" * 100)
    print("QUESTION:\n" + w(item["question"]))
    print("EQUIPMENT PROBLEM:\n" + w(item["equipment_problem"]))
    print("ANSWER:\n" + "\n".join(w(p) for p in item["answer"].split("\n") if p.strip()))
    print("TOOLS:\n" + "\n".join(f"  - {t}" for t in item["tools_required"]))
    print("STEPS:\n" + "\n".join(w(f"{i}. {s}") for i, s in enumerate(item["steps"], 1)))
    print("SAFETY:\n" + w(item["safety_info"]))
    print("TIPS:\n" + "\n".join(w(f"* {t}") for t in item["tips"]))
    print("-" * 100)


def ask(prompt: str) -> str:
    while True:
        ans = input(prompt).strip().lower()
        if ans in {"y", "n", "s", "q"}:
            return ans
        print("  please type y, n, s or q")


def pick_items(passed: list[dict], limit: int, seed: int) -> list[dict]:
    """Round-robin across categories so your 20+ labels cover all 5 categories evenly."""
    by_cat: dict[str, list[dict]] = {}
    for r in passed:
        by_cat.setdefault(r["category"], []).append(r)
    rng = random.Random(seed)
    for items in by_cat.values():
        rng.shuffle(items)
    ordered = []
    while any(by_cat.values()):
        for cat in list(by_cat):
            if by_cat[cat]:
                ordered.append(by_cat[cat].pop())
    return ordered[:limit]


def run(run_name: str, limit: int, seed: int) -> None:
    run_dir = config.DATA_DIR / run_name
    passed = read_jsonl(run_dir / "step2_passed.jsonl")
    if not passed:
        sys.exit(f"No gated items in {run_dir}. Run Step 2 first.")
    out_path = run_dir / "step3_human_labels.jsonl"
    done = {r["trace_id"] for r in read_jsonl(out_path)}
    queue = [r for r in pick_items(passed, limit, seed) if r["trace_id"] not in done]
    print(f"{len(done)} already labeled, {len(queue)} to go. Rubric reminder appears with each question.")

    for i, rec in enumerate(queue, start=len(done) + 1):
        show(rec["item"], rec["trace_id"], rec["category"], i, limit)
        labels: dict[str, int] = {}
        for dim, r in RUBRIC.items():
            print(f"\n{r['code']} {r['name']}: {r['rule']}")
            ans = ask(f"  {r['code']} pass? [y/n/s/q] ")
            if ans == "q":
                print(f"Saved. {i - 1} labeled so far -> {out_path}")
                return
            if ans == "s":
                labels = {}
                break
            labels[dim] = 1 if ans == "y" else 0
        if not labels:
            print("  skipped")
            continue
        note = input("  Optional note on why (Enter to skip): ").strip()
        record = LabelRecord(trace_id=rec["trace_id"], labeler="human", timestamp=now(), **labels)
        append_jsonl(out_path, record.model_dump() | {"category": rec["category"], "note": note or None})
        print(f"  saved (overall {'PASS' if record.overall_pass else 'FAIL'})")

    print(f"\nAll done -> {out_path}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--limit", type=int, default=20, help="how many items to label (spec minimum: 20)")
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()
    run(a.run, a.limit, a.seed)
