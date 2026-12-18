"""Calibration round 2: tell the teacher how its v1 standard scored against the 41 human
labels (as a judge) and ask for a revised standard + judge prompt.

Output: docs/teacher-phase1-rev2-output.md
"""
import json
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
    raise SystemExit(f"missing {name}")


def main():
    ledger = [json.loads(l) for l in (ROOT / "data" / "feedback_ledger.jsonl").read_text().splitlines() if l.strip()]
    adjs = {(r["run"], r["trace_id"]): r for r in
            [json.loads(l) for l in (ROOT / "data" / "teacher_adjudication_j8.jsonl").read_text().splitlines() if l.strip()]}
    from pipeline.rubric import RUBRIC
    from prompts.judge_prompts import JUDGE_PROMPTS
    rubric_text = "\n".join(f"{r['code']} {r['name']} ({dim}): {r['rule']}" for dim, r in RUBRIC.items())
    j7 = JUDGE_PROMPTS["j7_d1_examples"]
    j7_text = "SYSTEM:\n" + j7["system"] + "\n\nUSER:\n" + j7["user"]

    # rebuild the original user message
    sys_prompt = (ROOT / "docs" / "exploration" / "teacher-system-prompt.txt").read_text()
    tmpl = (ROOT / "docs" / "exploration" / "teacher-user-template.txt").read_text()
    # same per-item formatter as round 1
    def fmt_item(rec):
        it = rec["item"] or {}
        h = rec["human"]; j = rec["judge_j7"]
        lines = [
            f"### {rec['run']}/{rec['trace_id']} — category={rec['category']} difficulty={rec['difficulty']}",
            f"QUESTION: {it.get('question','')}",
            f"ANSWER: {it.get('answer','')}",
            f"EQUIPMENT_PROBLEM: {it.get('equipment_problem','')}",
            f"TOOLS_REQUIRED: {json.dumps(it.get('tools_required',[]), ensure_ascii=False)}",
            f"STEPS: {json.dumps(it.get('steps',[]), ensure_ascii=False)}",
            f"SAFETY_INFO: {it.get('safety_info','')}",
            f"TIPS: {json.dumps(it.get('tips',[]), ensure_ascii=False)}",
            f"HUMAN (owner): overall={'PASS' if h['overall_pass'] else 'FAIL'} | " + ", ".join(f"{k}={v}" for k, v in h["dims"].items()),
            f"HUMAN NOTE: {h.get('note') or '(none)'}",
            f"JUDGE j7: overall={'PASS' if j.get('overall_pass') else 'FAIL'} | " + ", ".join(f"{k}={v}" for k, v in j["dims"].items()),
        ]
        if j.get("reasoning"):
            lines.append("JUDGE j7 REASONING: " + json.dumps(j["reasoning"], ensure_ascii=False))
        return "\n".join(lines)
    items_text = "\n\n".join(fmt_item(r) for r in ledger)
    user1 = (tmpl.replace("{{ITEMS}}", items_text).replace("{{RUBRIC}}", rubric_text).replace("{{J7_PROMPT}}", j7_text))
    assistant1 = (ROOT / "docs" / "exploration" / "teacher-phase1-output.md").read_text()

    # agreement summary
    def agreement(dim):
        a = sum(1 for r in ledger if r["human"]["dims"][dim] == adjs[(r["run"], r["trace_id"])]["dims"][dim])
        return f"{a}/41 = {a/41:.1%}"
    j7a = {d: sum(1 for r in ledger if r["human"]["dims"][d] == r["judge_j7"]["dims"][d]) / 41 for d in DIMS}
    dis_lines = []
    for r in ledger:
        a = adjs[(r["run"], r["trace_id"])]
        ds = [d for d in DIMS if r["human"]["dims"][d] != a["dims"][d]]
        if not ds:
            continue
        dis_lines.append(f"\n### {r['run']}/{r['trace_id']} ({r['category']})")
        dis_lines.append("QUESTION: " + (r["item"].get("question") if r["item"] else "")[:300])
        for d in ds:
            dis_lines.append(f"- {d}: human={r['human']['dims'][d]} / your judge v1={a['dims'][d]}"
                             + (f" | human note: {r['human']['note']!r}" if r["human"].get("note") else ""))
            dis_lines.append(f"  your reasoning: {a['reasoning'][d]}")
    dis_text = "\n".join(dis_lines)

    revision = f"""CALIBRATION ROUND 2 — your standard v1 was turned into the judge prompt `j8_teacher_standard` and used to adjudicate the same 41 human-labeled items. It did not reproduce the owner's labels.

Agreement with the owner (n=41):
  D1 Answer Completeness: {agreement('answer_completeness')}  (the previous small-model judge j7 scored {j7a['answer_completeness']:.1%})
  D2 Safety Specificity:  {agreement('safety_specificity')}  (j7: {j7a['safety_specificity']:.1%})
  D3 Tool Realism:        {agreement('tool_realism')}  (j7: {j7a['tool_realism']:.1%})
  D4 Scope:               {agreement('scope_appropriateness')}  (j7: {j7a['scope_appropriateness']:.1%})
  D5 Context Clarity:     {agreement('context_clarity')}  (j7: {j7a['context_clarity']:.1%})
  D6 Tip Usefulness:      {agreement('tip_usefulness')}  (j7: {j7a['tip_usefulness']:.1%})

Diagnosis: v1 is much too strict on D1. It failed 23 answers the owner passed — demanding technical completeness the owner does not require (reassembly notes, diagnostic paths, model-specific resistance specs, ideal alternatives). The 8 items the owner DID fail on D1 point to the real bar: the homeowner cannot actually follow a workable path (e.g. multiple causes with no way to choose; a required part/step missing before disassembly; two repair paths awkwardly merged; an access assumption). Your D4 rule caught every owner D4-fail but also failed 8 answers the owner passed — the capability gate is right, but you extended it to preparation steps the owner tolerates (removing a cover, photographing wiring, a later safe check). D2/D5/D6 differ on a few items.

The owner's labels are ground truth for calibration. Where you still believe a label is objectively wrong or inconsistent, do NOT silently override it: implement the owner's label in the standard, and list the disputed label separately with a one-line reason.

ALL DISAGREEMENTS (human = owner; "your judge v1" = your standard applied as the judge):
{dis_text}

Please produce a REVISED v2 that reproduces the owner's labels as closely as possible while keeping the good parts of v1 (the capability gate, the D4 categories, the walkthrough ban, the examples). Re-derive the D1 bar from the 8 owner-fail examples vs the 33 owner-pass examples: fail only for the kinds of gaps the owner actually failed. Re-derive the D4 tolerance from the 8 owner-pass/human-tolerated gate-adjacent cases (e.g. safe preparation) vs the 4 items the owner failed on D4 that j7 missed (incl. corrected_v3_017). Update the worked examples and the judge prompt accordingly.

Return exactly these two sections, with these separator lines:
===STANDARD_V2===
(full updated docs/judge-standard-v2.md)
===JUDGE_PROMPT_V2===
(full updated judge system prompt; self-contained; same requirements as before; under ~2,200 words)
"""
    body = {
        "model": "gpt-6.3-astra",
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user1},
            {"role": "assistant", "content": assistant1},
            {"role": "user", "content": revision},
        ],
        "temperature": 0,
        "max_tokens": 16000,
    }
    print("messages chars:", sum(len(m["content"]) for m in body["messages"]))
    req = Request("https://api.surplusintelligence.ai/v1/chat/completions",
                  data=json.dumps(body).encode(),
                  headers={"Authorization": "Bearer " + load_env("LLM_API_KEY"),
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=900) as resp:
        data = json.load(resp)
    content = data["choices"][0]["message"]["content"]
    out = ROOT / "docs" / "exploration" / "teacher-phase1-rev2-output.md"
    out.write_text(content)
    print("finish:", data["choices"][0].get("finish_reason"), "chars:", len(content), "usage:", data.get("usage"))
    print("wrote", out)


if __name__ == "__main__":
    main()
