# DIY Repair Synthetic Data Pipeline

Generates synthetic Home DIY Repair Q&A data, gates it for quality, labels it with a human
and an LLM judge on 6 dimensions, analyses where it fails, and fixes the prompts.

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
| 5. Analysis | _coming_ | |
| 6. Iterate | _coming_ | |

Smoke test (5 items, cheap): `python -m pipeline.step1_generate --run smoke --per-category 1`
