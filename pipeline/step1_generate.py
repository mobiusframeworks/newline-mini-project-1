"""STEP 1: Generate Q&A items with an LLM (Instructor + Pydantic).

One structured prompt, filled in per category / sub-topic / difficulty, so all 5 categories
get equal coverage. Every call is logged (prompt version, category, model, timestamp,
raw response) to data/<run>/step1_generated.jsonl, including failures.

Usage:
    python -m pipeline.step1_generate --run baseline --prompt v1_baseline
    python -m pipeline.step1_generate --run test --prompt v1_baseline --per-category 1
"""

import argparse
import random
import sys
import time

from pipeline import config
from pipeline.schemas import GeneratedQA
from pipeline.utils import model_kwargs, append_jsonl, get_client, now, raw_text
from prompts.generator_prompts import CATEGORY_LABELS, GENERATOR_PROMPTS


def build_plan(per_category: int, seed: int) -> list[dict]:
    """Decide up front which (category, subtopic, difficulty) each item will be."""
    rng = random.Random(seed)
    plan = []
    for category, subtopics in config.CATEGORIES.items():
        for i in range(per_category):
            plan.append(
                {
                    "category": category,
                    "subtopic": subtopics[i % len(subtopics)],
                    "difficulty": rng.choice(config.DIFFICULTIES),
                }
            )
    rng.shuffle(plan)  # interleave categories so a mid-run crash doesn't skew the distribution
    return plan


def generate_one(client, prompt_version: str, spec: dict) -> tuple[GeneratedQA, str]:
    tmpl = GENERATOR_PROMPTS[prompt_version]
    user_msg = tmpl["user"].format(
        category_label=CATEGORY_LABELS[spec["category"]],
        subtopic=spec["subtopic"],
        difficulty=spec["difficulty"],
    )
    item, completion = client.chat.completions.create_with_completion(
        **model_kwargs(config.GENERATOR_MODEL),
        response_model=GeneratedQA,
        messages=[
            {"role": "system", "content": tmpl["system"]},
            {"role": "user", "content": user_msg},
        ],
        temperature=config.GENERATOR_TEMPERATURE,
        max_retries=config.MAX_RETRIES,  # Instructor re-asks the model if the JSON is malformed
        max_tokens=2000,
    )
    return item, raw_text(completion)


def run(run_name: str, prompt_version: str, per_category: int, seed: int) -> None:
    out_path = config.DATA_DIR / run_name / "step1_generated.jsonl"
    if out_path.exists():  # labels point at these items by trace_id, so never replace them silently
        sys.exit(f"{out_path} already exists. Use a new --run name, or delete data/{run_name}/ to start it over.")
    client = get_client(config.GENERATOR_MODEL)
    plan = build_plan(per_category, seed)

    ok = 0
    for n, spec in enumerate(plan, start=1):
        trace_id = f"{run_name}_{n:03d}"
        record = {
            "trace_id": trace_id,
            "run": run_name,
            "generator_prompt_version": prompt_version,
            **spec,
            "model": config.GENERATOR_MODEL,
            "temperature": config.GENERATOR_TEMPERATURE,
            "timestamp": now(),
        }
        try:
            item, raw = generate_one(client, prompt_version, spec)
            record |= {"status": "ok", "item": item.model_dump(), "raw_response": raw, "error": None}
            ok += 1
        except Exception as e:  # never crash the run on one bad output; log it and move on
            record |= {"status": "error", "item": None, "raw_response": None, "error": repr(e)[:2000]}
        append_jsonl(out_path, record)
        print(f"[{n}/{len(plan)}] {trace_id} {spec['category']:<20} {record['status']}")
        time.sleep(config.REQUEST_DELAY_SECONDS)

    print(f"\nDone: {ok}/{len(plan)} generated -> {out_path}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True, help="run name, e.g. baseline or corrected_v2")
    p.add_argument("--prompt", default="v1_baseline", choices=list(GENERATOR_PROMPTS))
    p.add_argument("--per-category", type=int, default=config.ITEMS_PER_CATEGORY)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    run(a.run, a.prompt, a.per_category, a.seed)
