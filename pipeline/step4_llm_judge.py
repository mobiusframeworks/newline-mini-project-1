"""STEP 4: LLM-as-Judge on the same 6 dimensions.

Independent of the generator: its own prompt (prompts/judge_prompts.py), temperature 0,
structured output via Instructor. The judge reasons briefly per dimension before its verdict;
the reasons are logged so you can see WHY an item failed (useful in Step 6).

Each judge prompt version writes its own file, so Phase A can re-judge the same items
without touching the baseline labels:
    data/<run>/step4_judge_<version>.jsonl

Usage:
    python -m pipeline.step4_llm_judge --run baseline --judge j1_baseline
"""

import argparse
import json
import sys
import time

from pydantic import BaseModel, Field

from pipeline import config
from pipeline.schemas import LabelRecord
from pipeline.utils import model_kwargs, get_client, now, raw_text, read_jsonl, write_jsonl
from prompts.judge_prompts import JUDGE_PROMPTS


class DimVerdict(BaseModel):
    reasoning: str = Field(description="One short sentence citing the item")
    passed: bool


class JudgeOutput(BaseModel):
    answer_completeness: DimVerdict
    safety_specificity: DimVerdict
    tool_realism: DimVerdict
    scope_appropriateness: DimVerdict
    context_clarity: DimVerdict
    tip_usefulness: DimVerdict


def judge_one(client, version: str, item: dict) -> tuple[JudgeOutput, str]:
    tmpl = JUDGE_PROMPTS[version]
    out, completion = client.chat.completions.create_with_completion(
        **model_kwargs(config.JUDGE_MODEL),
        response_model=JudgeOutput,
        messages=[
            {"role": "system", "content": tmpl["system"]},
            {"role": "user", "content": tmpl["user"].format(item_json=json.dumps(item, indent=2))},
        ],
        temperature=config.JUDGE_TEMPERATURE,
        max_retries=config.MAX_RETRIES,
        max_tokens=8000,  # reasoning model: 1500 truncated 26/55, 4000 still truncated 3/55
    )
    return out, raw_text(completion)


def run(run_name: str, version: str, retry_errors: bool = False) -> None:
    run_dir = config.DATA_DIR / run_name
    items = read_jsonl(run_dir / "step2_passed.jsonl")
    if not items:
        sys.exit(f"No gated items in {run_dir}. Run Step 2 first.")
    client = get_client(config.JUDGE_MODEL)

    # --retry-errors: keep existing successful judgments, re-call the judge only for failed ones.
    prev_path = run_dir / f"step4_judge_{version}.jsonl"
    prev_ok = {r["trace_id"]: r for r in read_jsonl(prev_path) if r.get("status") == "ok"} \
        if retry_errors and prev_path.exists() else {}

    rows = []
    for n, rec in enumerate(items, start=1):
        if rec["trace_id"] in prev_ok:
            rows.append(prev_ok[rec["trace_id"]])
            continue
        base = {"trace_id": rec["trace_id"], "category": rec["category"],
                "judge_prompt_version": version, "model": config.JUDGE_MODEL,
                "temperature": config.JUDGE_TEMPERATURE}
        try:
            out, raw = judge_one(client, version, rec["item"])
            label = LabelRecord(trace_id=rec["trace_id"], labeler="llm_judge", judge_prompt_version=version,
                                timestamp=now(), **{d: int(getattr(out, d).passed) for d in config.DIMENSIONS})
            rows.append(label.model_dump() | base | {
                "status": "ok",
                "reasoning": {d: getattr(out, d).reasoning for d in config.DIMENSIONS},
                "raw_response": raw,
            })
            verdict = "PASS" if label.overall_pass else "FAIL " + ",".join(
                d for d in config.DIMENSIONS if getattr(label, d) == 0)
        except Exception as e:  # log and continue; one bad call never kills the run
            rows.append(base | {"status": "error", "error": repr(e)[:2000], "timestamp": now()})
            verdict = "ERROR"
        print(f"[{n}/{len(items)}] {rec['trace_id']} {verdict}")
        time.sleep(config.REQUEST_DELAY_SECONDS)

    out_path = run_dir / f"step4_judge_{version}.jsonl"
    write_jsonl(out_path, rows)
    ok = [r for r in rows if r["status"] == "ok"]
    if ok:
        print(f"\nOverall pass (LLM judge): {sum(r['overall_pass'] for r in ok) / len(ok):.0%} of {len(ok)}")
        for d in config.DIMENSIONS:
            print(f"  {d:<24} {sum(r[d] for r in ok) / len(ok):.0%}")
    print(f"-> {out_path}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--judge", default="j1_baseline", choices=list(JUDGE_PROMPTS))
    p.add_argument("--retry-errors", action="store_true", help="re-judge only items whose last judgment errored")
    a = p.parse_args()
    run(a.run, a.judge, a.retry_errors)
