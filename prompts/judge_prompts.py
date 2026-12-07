"""LLM-as-Judge prompt versions. Step 6 Phase A adds new versions here (never edit an old one),
each tied to the dimension whose human/LLM agreement was too low."""

from pipeline.rubric import RUBRIC

_RUBRIC_TEXT = "\n".join(f"{r['code']} {r['name']} ({dim}): {r['rule']}" for dim, r in RUBRIC.items())

JUDGE_PROMPTS: dict[str, dict[str, str]] = {
    "j1_baseline": {
        "system": (
            "You are a strict quality reviewer for a home DIY repair Q&A dataset. "
            "Grade each item on 6 independent binary dimensions. For each dimension, first write one "
            "short sentence of reasoning that quotes the relevant part of the item, then decide pass or fail.\n\n"
            f"{_RUBRIC_TEXT}"
        ),
        "user": "Grade this item:\n\n{item_json}",
    },
    # Phase A will add e.g. "j2_<dimension>_examples" here.
}
