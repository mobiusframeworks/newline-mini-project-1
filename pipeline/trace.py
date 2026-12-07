"""Per-item trace record: one row per item stitching Steps 1-4 together, so any label can be
audited end to end (which prompt made it, did it clear the gate, how the human and the judge
labeled it, and where they agree)."""

from pipeline import config
from pipeline.utils import read_jsonl, write_jsonl


def load_judge(run_name: str, judge_version: str) -> dict[str, dict]:
    rows = read_jsonl(config.DATA_DIR / run_name / f"step4_judge_{judge_version}.jsonl")
    return {r["trace_id"]: r for r in rows if r.get("status") == "ok"}


def load_human(run_name: str) -> dict[str, dict]:
    return {r["trace_id"]: r for r in read_jsonl(config.DATA_DIR / run_name / "step3_human_labels.jsonl")}


def build(run_name: str, judge_version: str) -> list[dict]:
    run_dir = config.DATA_DIR / run_name
    gen = read_jsonl(run_dir / "step1_generated.jsonl")
    gate = {r["trace_id"]: r for r in read_jsonl(run_dir / "step2_gate_log.jsonl")}
    human, judge = load_human(run_name), load_judge(run_name, judge_version)

    traces = []
    for g in gen:
        tid = g["trace_id"]
        gt, h, j = gate.get(tid, {}), human.get(tid), judge.get(tid)
        failed_checks = [k for k, c in gt.get("checks", {}).items() if not c["pass"]]
        if gt.get("duplicate"):
            failed_checks.append("duplicate")
        rec = {
            "trace_id": tid,
            "run": run_name,
            "category": g["category"],
            "subtopic": g.get("subtopic"),
            "difficulty": g.get("difficulty"),
            "generation": {"prompt_version": g["generator_prompt_version"], "model": g["model"],
                           "temperature": g["temperature"], "timestamp": g["timestamp"], "status": g["status"]},
            "gate": {"cleared": gt.get("cleared_gate", False), "failed_checks": failed_checks},
            "human": None,
            "llm_judge": None,
            "agreement": None,
        }
        if h:
            rec["human"] = {d: h[d] for d in config.DIMENSIONS} | {
                "overall_pass": h["overall_pass"], "timestamp": h["timestamp"], "note": h.get("note")}
        if j:
            rec["llm_judge"] = {d: j[d] for d in config.DIMENSIONS} | {
                "overall_pass": j["overall_pass"], "prompt_version": j["judge_prompt_version"],
                "model": j["model"], "timestamp": j["timestamp"], "reasoning": j.get("reasoning")}
        if h and j:
            rec["agreement"] = {d: "match" if h[d] == j[d] else "mismatch" for d in config.DIMENSIONS}
        traces.append(rec)

    write_jsonl(run_dir / f"trace_records_{judge_version}.jsonl", traces)
    return traces
