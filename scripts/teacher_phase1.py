"""Phase 1: ask the teacher model (gpt-6.3-astra) to read the 41 human labels,
the fixed rubric, the owner's feedback and the current j7 judge prompt, and write
the authoritative grading standard + a ready-to-paste judge system prompt.

Output: docs/teacher-phase1-output.md (raw model response)
"""
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DIMS = ["answer_completeness", "safety_specificity", "tool_realism",
        "scope_appropriateness", "context_clarity", "tip_usefulness"]


def load_env(name):
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"missing {name} in .env")


def fmt_item(rec: dict) -> str:
    it = rec["item"] or {}
    h = rec["human"]
    j = rec["judge_j7"]
    human_dims = ", ".join(f"{k}={v}" for k, v in h["dims"].items())
    jd = j["dims"]
    judge_dims = ", ".join(f"{k}={v}" for k, v in jd.items())
    reasoning = j.get("reasoning") or {}
    lines = [
        f"### {rec['run']}/{rec['trace_id']} — category={rec['category']} difficulty={rec['difficulty']}",
        f"QUESTION: {it.get('question', '')}",
        f"ANSWER: {it.get('answer', '')}",
        f"EQUIPMENT_PROBLEM: {it.get('equipment_problem', '')}",
        f"TOOLS_REQUIRED: {json.dumps(it.get('tools_required', []), ensure_ascii=False)}",
        f"STEPS: {json.dumps(it.get('steps', []), ensure_ascii=False)}",
        f"SAFETY_INFO: {it.get('safety_info', '')}",
        f"TIPS: {json.dumps(it.get('tips', []), ensure_ascii=False)}",
        f"HUMAN (owner): overall={'PASS' if h['overall_pass'] else 'FAIL'} | {human_dims}",
        f"HUMAN NOTE: {h.get('note') or '(none)'}",
        f"JUDGE j7: overall={'PASS' if j.get('overall_pass') else 'FAIL'} | {judge_dims}",
    ]
    if reasoning:
        lines.append("JUDGE j7 REASONING: " + json.dumps({d: reasoning.get(d, "") for d in DIMS}, ensure_ascii=False))
    return "\n".join(lines)


def main():
    ledger = [json.loads(l) for l in (ROOT / "data" / "feedback_ledger.jsonl").read_text().splitlines() if l.strip()]
    items_text = "\n\n".join(fmt_item(r) for r in ledger)
    from pipeline.rubric import RUBRIC
    from prompts.judge_prompts import JUDGE_PROMPTS
    rubric_text = "\n".join(
        f"{r['code']} {r['name']} ({dim}): {r['rule']}" for dim, r in RUBRIC.items())
    j7 = JUDGE_PROMPTS["j7_d1_examples"]
    j7_text = "SYSTEM:\n" + j7["system"] + "\n\nUSER:\n" + j7["user"]
    system_prompt = (ROOT / "docs" / "exploration" / "teacher-system-prompt.txt").read_text()
    user_template = (ROOT / "docs" / "exploration" / "teacher-user-template.txt").read_text()
    user = (user_template.replace("{{ITEMS}}", items_text)
            .replace("{{RUBRIC}}", rubric_text)
            .replace("{{J7_PROMPT}}", j7_text))
    body = {
        "model": "gpt-6.3-astra",
        "messages": [{"role": "system", "content": system_prompt},
                     {"role": "user", "content": user}],
        "temperature": 0,
        "max_tokens": 16000,
    }
    print("input chars:", len(system_prompt) + len(user), "items:", len(ledger))
    req = Request("https://api.surplusintelligence.ai/v1/chat/completions",
                  data=json.dumps(body).encode(),
                  headers={"Authorization": "Bearer " + load_env("LLM_API_KEY"),
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=900) as resp:
        data = json.load(resp)
    choice = data["choices"][0]
    content = choice["message"]["content"]
    out = ROOT / "docs" / "exploration" / "teacher-phase1-output.md"
    out.write_text(content)
    print("finish:", choice.get("finish_reason"), "| chars:", len(content), "| usage:", data.get("usage"))
    print("wrote", out)


if __name__ == "__main__":
    main()
