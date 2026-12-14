"""STEP 2: First-pass data-quality gate.

Per item (drop on fail):
  - schema: strict Pydantic QAItem (7 fields, steps >= 3, tools >= 1, tips >= 1, safety non-empty)
  - d1..d6 pre-checks: cheap rules, one per quality dimension. NOT the real evaluation,
    just a filter so humans and the judge don't waste time on obviously bad items.
Per batch (regenerate on fail):
  - dedup: normalized-question exact match + near-duplicate (string similarity)
  - distribution: every category >= MIN_CATEGORY_SHARE of the surviving items (benchmark is 20% each)

Outputs in data/<run>/:
  step2_gate_log.jsonl   one row per item with every check's pass/fail and reason
  step2_passed.jsonl     the items that go on to Steps 3 and 4
  step2_report.json      pass rate, drops per check, duplicates removed, category counts, verdict

Usage:
    python -m pipeline.step2_quality_gate --run baseline
"""

import argparse
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher

from pydantic import ValidationError

from pipeline import config
from pipeline.schemas import QAItem
from pipeline.utils import now, read_jsonl, write_json, write_jsonl

# ---- Block-lists and thresholds (tune these, and log the change in the iteration log) ----
GENERIC_SAFETY = ["be careful", "use caution", "stay safe", "be safe", "exercise caution", "safety first"]
GENERIC_TIPS = ["good luck", "take your time", "be patient", "you can do it", "have fun", "be careful", "stay safe"]
PRO_TOOL_TERMS = [
    "professional-grade", "professional grade", "trade-only", "industrial", "commercial-grade",
    "specialty", "specialized", "manifold gauge", "refrigerant", "recovery machine", "vacuum pump",
    "pipe threader", "conduit bender", "megger", "oscilloscope", "thermal imaging", "borescope",
    "press tool", "core drill",
]
# Jobs a homeowner should not do: if mentioned, the answer must send them to a pro.
PRO_ONLY_TOPICS = ["gas line", "gas leak", "main panel", "service panel", "breaker panel wiring",
                   "refrigerant leak", "low refrigerant", "add refrigerant", "recharge", "sealed system", "asbestos", "load-bearing", "main water line"]
PRO_REFERRAL = ["professional", "licensed", "electrician", "plumber", "technician", "contractor", "hvac pro", "utility company",
                "gas company", "fire department"]

MIN_ANSWER_CHARS = 300       # D1 (benchmark answers are ~700-1,300 chars)
MIN_SAFETY_CHARS = 80        # D2
MIN_SPECIFIC_SAFETY_CHARS = 60  # D2: what must remain once generic phrases are removed
MIN_QUESTION_CHARS = 30      # D5
MIN_TIP_CHARS = 25           # D6
TIP_STEP_SIMILARITY = 0.85   # D6: a tip this similar to a step is just a restated step
DUP_SIMILARITY = 0.90        # dedup threshold on normalized questions


def _has_any(text: str, terms: list[str]) -> list[str]:
    t = text.lower()
    return [term for term in terms if re.search(rf"\b{re.escape(term)}s?\b", t)]


def _words(text: str) -> set[str]:
    """First 4 letters of each word, so 'washing machine' matches 'washer'."""
    return {w[:4] for w in re.findall(r"[a-z]{4,}", text.lower())}


def precheck_d1(it: QAItem) -> str | None:
    if len(it.answer) < MIN_ANSWER_CHARS:
        return f"answer only {len(it.answer)} chars (< {MIN_ANSWER_CHARS})"
    return None


def precheck_d2(it: QAItem) -> str | None:
    if len(it.safety_info) < MIN_SAFETY_CHARS:
        return f"safety_info only {len(it.safety_info)} chars (< {MIN_SAFETY_CHARS})"
    if hits := _has_any(it.safety_info, GENERIC_SAFETY):
        # "Use caution when chiseling: cut away from your body" is specific. Fail only if little is left without the phrase.
        rest = it.safety_info.lower()
        for h in hits:
            rest = rest.replace(h, "")
        if len(rest.strip()) < MIN_SPECIFIC_SAFETY_CHARS:
            return f"generic safety phrase: {hits}"
    return None


def precheck_d3(it: QAItem) -> str | None:
    bad = [tool for tool in it.tools_required if _has_any(tool, PRO_TOOL_TERMS)]
    return f"pro/specialty tools: {bad}" if bad else None


def precheck_d4(it: QAItem) -> str | None:
    text = " ".join([it.question, it.answer, *it.steps, it.safety_info, *it.tips])
    if (topics := _has_any(text, PRO_ONLY_TOPICS)) and not _has_any(text, PRO_REFERRAL):
        return f"mentions {topics} but never refers to a professional"
    return None


def precheck_d5(it: QAItem) -> str | None:
    if len(it.question) < MIN_QUESTION_CHARS:
        return f"question only {len(it.question)} chars (< {MIN_QUESTION_CHARS})"
    if not (_words(it.equipment_problem) & _words(it.answer + " " + " ".join(it.steps))):
        return "answer never mentions the equipment_problem"
    return None


def precheck_d6(it: QAItem) -> str | None:
    for tip in it.tips:
        if len(tip) < MIN_TIP_CHARS:
            return f"tip too short: {tip!r}"
        if hits := _has_any(tip, GENERIC_TIPS):
            return f"generic tip phrase {hits}: {tip!r}"
        for step in it.steps:
            if SequenceMatcher(None, tip.lower(), step.lower()).ratio() >= TIP_STEP_SIMILARITY:
                return f"tip restates a step: {tip!r}"
    return None


PRECHECKS = {
    "d1_answer_completeness": precheck_d1,
    "d2_safety_specificity": precheck_d2,
    "d3_tool_realism": precheck_d3,
    "d4_scope_appropriateness": precheck_d4,
    "d5_context_clarity": precheck_d5,
    "d6_tip_usefulness": precheck_d6,
}


def check_item(rec: dict) -> dict:
    """Run every per-item check and record each result (not just the first failure)."""
    checks: dict[str, dict] = {}
    if rec.get("status") != "ok" or rec.get("item") is None:
        checks["generation"] = {"pass": False, "reason": rec.get("error") or "no item"}
        return checks
    try:
        item = QAItem(**rec["item"])
        checks["schema"] = {"pass": True, "reason": None}
    except ValidationError as e:
        errs = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        checks["schema"] = {"pass": False, "reason": errs}
        return checks  # field-level rules can't run on a broken item
    for name, fn in PRECHECKS.items():
        reason = fn(item)
        checks[name] = {"pass": reason is None, "reason": reason}
    return checks


def normalize(q: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", q.lower())).strip()


def benchmark_shares() -> dict[str, float]:
    path = config.DATA_DIR / "benchmark_distribution.json"
    if path.exists():
        return json.loads(path.read_text())["shares"]
    return {c: 0.2 for c in config.CATEGORIES}  # documented uniform split: 1,000 per category


def run(run_name: str) -> bool:
    run_dir = config.DATA_DIR / run_name
    records = read_jsonl(run_dir / "step1_generated.jsonl")
    if not records:
        sys.exit(f"No Step 1 output in {run_dir}. Run step1_generate first.")

    gate_log, survivors = [], []
    for rec in records:
        checks = check_item(rec)
        passed = all(c["pass"] for c in checks.values())
        gate_log.append({"trace_id": rec["trace_id"], "category": rec["category"],
                         "passed_item_checks": passed, "checks": checks, "timestamp": now()})
        if passed:
            survivors.append(rec)

    # Dedup on the items that passed per-item checks (keep the first one seen).
    kept, seen, dup_ids = [], [], []
    for rec in survivors:
        q = normalize(rec["item"]["question"])
        if any(q == s or SequenceMatcher(None, q, s).ratio() >= DUP_SIMILARITY for s in seen):
            dup_ids.append(rec["trace_id"])
            continue
        seen.append(q)
        kept.append(rec)
    for row in gate_log:
        row["duplicate"] = row["trace_id"] in dup_ids
        row["cleared_gate"] = row["passed_item_checks"] and not row["duplicate"]

    # Category distribution vs the benchmark.
    counts = Counter(r["category"] for r in kept)
    total = len(kept) or 1
    bench = benchmark_shares()
    distribution = {
        c: {"count": counts.get(c, 0), "share": round(counts.get(c, 0) / total, 3),
            "benchmark_share": bench.get(c, 0.2), "pass": counts.get(c, 0) / total >= config.MIN_CATEGORY_SHARE}
        for c in config.CATEGORIES
    }
    dist_ok = all(d["pass"] for d in distribution.values())

    drops = Counter(name for row in gate_log for name, c in row["checks"].items() if not c["pass"])
    schema_total = sum(1 for r in gate_log if "schema" in r["checks"])
    schema_pass = sum(1 for r in gate_log if r["checks"].get("schema", {}).get("pass"))
    gate_pass_rate = len(kept) / len(records)
    enough = len(kept) >= 50
    report = {
        "run": run_name,
        "timestamp": now(),
        "generated": len(records),
        "schema_pass_rate": round(schema_pass / schema_total, 3) if schema_total else 0.0,
        "passed_item_checks": len(survivors),
        "drops_per_check": dict(drops),
        "duplicates_removed": len(dup_ids),
        "duplicate_ids": dup_ids,
        "cleared_gate": len(kept),
        "gate_pass_rate": round(gate_pass_rate, 3),
        "category_distribution": distribution,
        "min_category_share": config.MIN_CATEGORY_SHARE,
        "distribution_pass": dist_ok,
        "at_least_50_items": enough,
        "batch_verdict": "PASS" if dist_ok and enough else "REGENERATE",
    }

    write_jsonl(run_dir / "step2_gate_log.jsonl", gate_log)
    write_jsonl(run_dir / "step2_passed.jsonl", kept)
    write_json(run_dir / "step2_report.json", report)

    print(f"Generated: {len(records)} | schema pass: {report['schema_pass_rate']:.0%} | "
          f"cleared gate: {len(kept)} ({gate_pass_rate:.0%}) | duplicates removed: {len(dup_ids)}")
    print("Drops per check:", dict(drops) or "none")
    for c, d in distribution.items():
        print(f"  {c:<22} {d['count']:>3}  {d['share']:>6.1%}  {'ok' if d['pass'] else 'UNDER-REPRESENTED'}")
    print(f"Batch verdict: {report['batch_verdict']}")
    if report["batch_verdict"] != "PASS":
        print("-> Improve the generator prompt (or switch model), or raise --per-category, then re-run Step 1.")
    return report["batch_verdict"] == "PASS"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    ok = run(p.parse_args().run)
    sys.exit(0 if ok else 1)
