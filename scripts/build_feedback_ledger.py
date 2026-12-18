"""Phase 0: build one feedback ledger from all human labels + the current judge (j7) verdicts."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIMS = ["answer_completeness", "safety_specificity", "tool_realism",
        "scope_appropriateness", "context_clarity", "tip_usefulness"]


def rows(p: Path):
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


out = []
for run in ["baseline", "corrected_v2", "corrected_v3"]:
    d = ROOT / "data" / run
    humans = {r["trace_id"]: r for r in rows(d / "step3_human_labels.jsonl")}
    if not humans:
        continue
    passed = {r["trace_id"]: r for r in rows(d / "step2_passed.jsonl")}
    judge = {r["trace_id"]: r for r in rows(d / "step4_judge_j7_d1_examples.jsonl")}
    for tid, h in humans.items():
        rec = passed.get(tid, {})
        j = judge.get(tid, {})
        out.append({
            "run": run,
            "trace_id": tid,
            "category": rec.get("category", h.get("category")),
            "difficulty": rec.get("difficulty"),
            "item": rec.get("item"),
            "human": {"dims": {k: int(h.get(k, 0)) for k in DIMS},
                      "overall_pass": bool(h.get("overall_pass")),
                      "note": h.get("note")},
            "judge_j7": {"dims": {k: int(j.get(k, 0)) for k in DIMS},
                         "overall_pass": j.get("overall_pass"),
                         "prompt_version": j.get("judge_prompt_version"),
                         "reasoning": j.get("reasoning")},
            "disagreement_dims": [k for k in DIMS if int(h.get(k, 0)) != int(j.get(k, 0))],
        })

path = ROOT / "data" / "feedback_ledger.jsonl"
path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
print("wrote", path, "rows:", len(out))
from collections import Counter
print("by run:", Counter(r["run"] for r in out))
print("disagreements:", Counter(d for r in out for d in r["disagreement_dims"]))
