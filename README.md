# DIY Repair Synthetic Data Pipeline

Generates synthetic Home DIY Repair Q&A data, gates it for quality, labels it with a human
and an LLM judge on 6 dimensions, analyses where it fails, and fixes the prompts.

**Status:** the code is complete and passes its offline check. The real model runs and human labels are still to do.
To run it step by step, or to reuse it in another domain, follow the [playbook](docs/PLAYBOOK.md).

## Setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then fill in your provider details (never commit .env)
```

## Steps (run from this folder)
| Step | Command | Output |
|---|---|---|
| 0. Study benchmark | `python -m pipeline.step0_explore_benchmark` | `data/benchmark_distribution.json` |
| 1. Generate | `python -m pipeline.step1_generate --run baseline --prompt v1_baseline` | `data/baseline/step1_generated.jsonl` |
| 2. Quality gate | `python -m pipeline.step2_quality_gate --run baseline` | `data/baseline/step2_report.json`, `step2_passed.jsonl`, `step2_gate_log.jsonl` |
| 3. Human labels (you!) | `python -m pipeline.step3_human_label --run baseline --limit 20` | `data/baseline/step3_human_labels.jsonl` |
| 4. LLM judge | `python -m pipeline.step4_llm_judge --run baseline --judge j1_baseline` | `data/baseline/step4_judge_j1_baseline.jsonl` |
| 5. Analysis | `python -m pipeline.step5_analyze --run baseline --judge j1_baseline` | `data/baseline/step5_metrics_*.json`, `trace_records_*.jsonl`, `visualizations/*.png` |
| 6. Iterate | `python -m pipeline.step6_iterate calibrate / diagnose / log ...` | `ITERATION_LOG.md` |

Check the code first (offline, free): `python -m checks.selfcheck`

Smoke test (5 items, cheap): `python -m pipeline.step1_generate --run smoke --per-category 1`

## The full loop
1. **Baseline**: Steps 1 to 5 with `--run baseline`, generator `v1_baseline`, judge `j1_baseline`. Log it as iteration 1 (`--phase Baseline`).
2. **Phase A, calibrate the judge**: `step6_iterate calibrate --run baseline --judge j1_baseline` shows the worst-agreeing dimension and every disagreement.
   Add a new judge version (e.g. `j2_d2_examples`) in `prompts/judge_prompts.py`, re-run Step 4 and Step 5 with `--judge j2_d2_examples` on the same items, then log it (`--phase A`).
   Repeat until every dimension is at least 80%. Step 1 is never re-run here.
3. **Phase B, fix the generator**: `step6_iterate diagnose --run baseline --judge <calibrated judge>` names the worst segment and dimension.
   Add a new generator version in `prompts/generator_prompts.py`, then run Steps 1 to 4 with `--run corrected_v2 --prompt v2_...`,
   label 20 of the new items too (Step 3), and run `step5_analyze --run corrected_v2 --judge <calibrated judge> --baseline-run baseline`.
   This writes `data/corrected_v2/before_after_<judge>.json` with the improvement ratio, plus the before/after charts. Log it (`--phase B`).

## Reading the results
- `data/<run>/step2_report.json` is the data-quality gate report: pass rate, drops per check, duplicates, category split vs the benchmark.
- `visualizations/segment_heatmap_*.png` is the main diagnostic: pale cells are where to aim the next prompt fix.
- `visualizations/agreement_<run>.png` has one panel per judge version, so it shows Phase A before and after.
- `trace_records_<judge>.jsonl` has one line per item covering generation, gate, human, judge and agreement, so any label can be audited.
- Improvement = (baseline failure - corrected failure) / baseline failure. The target is at least 0.80.
