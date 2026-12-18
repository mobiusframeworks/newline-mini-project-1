"""Phase 2: the teacher model (gpt-6.3-astra) adjudicates the 41 human-labeled items
using the teacher-authored j8_teacher_standard prompt. Compares to the human labels.

Usage: python3 scripts/teacher_adjudicate.py [--workers 3]
Writes: data/teacher_adjudication_j8.jsonl
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("JUDGE_MODEL", "gpt-6.3-astra")

from pipeline import config  # noqa: E402
from pipeline.utils import get_client, now  # noqa: E402
from pipeline.step4_llm_judge import judge_one  # noqa: E402
from pipeline.rubric import RUBRIC  # noqa: E402

DIMS = list(RUBRIC.keys())
JUDGE = "j8_teacher_standard"


def grade(client, rec, judge):
    try:
        out, _ = judge_one(client, judge, rec["item"])
        dims = {d: int(getattr(out, d).passed) for d in DIMS}
        reasoning = {d: getattr(out, d).reasoning for d in DIMS}
        return {"run": rec["run"], "trace_id": rec["trace_id"], "category": rec["category"],
                "status": "ok", "model": config.JUDGE_MODEL, "judge_prompt_version": judge,
                "timestamp": now(), "dims": dims, "overall_pass": all(dims.values()),
                "reasoning": reasoning}
    except Exception as e:  # keep going; report failures
        return {"run": rec.get("run"), "trace_id": rec.get("trace_id"), "status": "error",
                "error": repr(e)[:1000], "timestamp": now()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--judge", default="j8_teacher_standard")
    a = p.parse_args()
    if config.JUDGE_MODEL != "gpt-6.3-astra":
        sys.exit(f"JUDGE_MODEL is {config.JUDGE_MODEL}; set JUDGE_MODEL=gpt-6.3-astra")
    ledger = [json.loads(l) for l in (ROOT / "data" / "feedback_ledger.jsonl").read_text().splitlines() if l.strip()]
    if a.limit:
        ledger = ledger[:a.limit]
    client = get_client(config.JUDGE_MODEL)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(lambda r: grade(client, r, a.judge), ledger))
    out = ROOT / "data" / f"teacher_adjudication_{a.judge}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

    ok = [r for r in rows if r["status"] == "ok"]
    print(f"judged ok {len(ok)}/{len(rows)} -> {out}")
    hum = {(r["run"], r["trace_id"]): r["human"] for r in ledger}
    print("\nAGREEMENT (teacher j8 vs human), n=%d" % len(ok))
    for d in DIMS:
        agree = sum(1 for r in ok if r["dims"][d] == hum[(r["run"], r["trace_id"])]["dims"][d])
        hpass = sum(1 for r in ok if hum[(r["run"], r["trace_id"])]["dims"][d])
        tpass = sum(1 for r in ok if r["dims"][d])
        print(f"  {d:<24} agreement {agree}/{len(ok)} = {agree/len(ok):.0%} | human pass {hpass} | teacher pass {tpass}")
    print("\nDISAGREEMENTS")
    for r in ok:
        h = hum[(r["run"], r["trace_id"])]
        ds = [d for d in DIMS if r["dims"][d] != h["dims"][d]]
        if ds:
            print(f"- {r['run']}/{r['trace_id']} {ds}")
            for d in ds:
                print(f"    human {d}={h['dims'][d]} note={h.get('note')!r}")
                print(f"    teacher {d}={r['dims'][d]}: {r['reasoning'][d]}")


if __name__ == "__main__":
    main()
