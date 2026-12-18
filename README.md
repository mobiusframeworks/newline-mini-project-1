# DIY Repair Synthetic Data Pipeline

Synthetic-data generation + human/LLM-judge evaluation for home-DIY repair Q&A. An LLM generates
question/answer items across five categories; a Pydantic schema and heuristic gate filter them; a
human labels 20 items per run blind on six rubric dimensions; an LLM judge scores the same six
dimensions with per-dimension reasoning; the eval loop then calibrates the judge (Phase A) and
fixes the generator prompt from the error analysis (Phase B).

**Headline (baseline → corrected_v3, judge `j7_d1_examples`, 20 human labels per run):**
baseline failure rate **34.5% → 5.1% (85% improvement, target ≥ 80%)**; judge overall pass
**94.9%** (target ≥ 80%); judge–human agreement **90–100%** on every dimension (target ≥ 80%)
measured on labels the judge prompt never saw.

## Results

| Metric | Target | Baseline | Corrected (`corrected_v3`, `v3_fewshot`) |
|---|---|---|---|
| Overall failure rate (LLM judge) | baseline ≥ 15% | 34.5% | 5.1% |
| Improvement ratio | ≥ 80% | — | **0.852** |
| Overall pass rate (LLM judge) | ≥ 80% | 65.5% | 94.9% |
| Min human/LLM agreement | ≥ 80% per dim | 80% (D1, D3) | 90% (D4) |
| Schema pass rate | ≥ 95% | 100% | 100% |
| Quality-gate pass rate | — | 87.3% (55/63) | 98.3% (59/60) |
| Items generated / human-labeled | ≥ 50 / ≥ 20 | 63 / 20 | 60 / 20 |
| Category share (5 categories) | 18–22% each | 18.2–21.8% | 18.6–20.3% |

Human-label check (n = 20 each): baseline **55% failure → 5% (1/20) failure**, improvement 0.909.
Human overall pass on corrected_v3 is **95%**.

Per-dimension LLM-judge pass rate (target from `config.DIM_THRESHOLDS`):

| Dim | Baseline | corrected_v2 | corrected_v3 | Target |
|---|---|---|---|---|
| D1 Answer Completeness | 90.9% | 96.6% | **100%** | 85% |
| D2 Safety Specificity | 94.5% | 96.6% | **100%** | 90% |
| D3 Tool Realism | 100% | 100% | **100%** | 95% |
| D4 Scope Appropriateness | 76.4% | 100% | **94.9%** | 95% |
| D5 Context Clarity | 100% | 100% | **100%** | 90% |
| D6 Tip Usefulness | 98.2% | 98.3% | **100%** | 85% |
| Overall pass | 65.5% | 91.4% | **94.9%** | 80% |

D4 is **one item short** of its 95% per-dimension target: 56/59 = 94.9% (3 D4 fails:
`corrected_v3_019`, `_026`, `_029` — two are unlabelled items; `_026` is the one D4 disagreement in
the 20 labels, human PASS vs judge FAIL). All the headline success criteria above are met.
`corrected_v3` is the final run; `corrected_v2` (`v2_scope_deferral`) was the intermediate run
(improvement 0.751, just under target).

### Visualizations

![Before/after per dimension](visualizations/before_after_per_dimension.png)

![Per-dimension pass rate before/after](visualizations/per_dim_pass_rate_before_after.png)

![Agreement — corrected_v3](visualizations/agreement_corrected_v3.png)

![Failure heatmap — corrected_v3](visualizations/segment_heatmap_corrected_v3_j7_d1_examples.png)

![Category distribution — corrected_v3](visualizations/category_distribution_corrected_v3.png)

More in `visualizations/`: baseline judge-by-judge agreement (`agreement_baseline.png`), all seven
baseline heatmaps, and per-run pass rates for baseline / corrected_v2 / corrected_v3.

## The iteration story (10 logged iterations)

- **Phase A — calibrate the judge (iterations 1–7, same 55 baseline items, no regeneration).**
  Started with judge `j1_baseline`: human/LLM agreement was 60% on D4 and 65% on D1 (judge too
  lenient). Seven judge versions later, `j7_d1_examples` cleared the 80% bar on all six
  dimensions: D1 80, D2 90, D3 80, D4 95, D5 85, D6 85. What moved it: an explicit high-risk job
  list (mechanical > letting the judge classify risk), judging the opening recommendation rather
  than a closing disclaimer, fencing calibration text to the targeted dimension, and finally, once
  rule rewording plateaued at 70% on D1, two worked pass/fail examples from reviewed items.
- **Phase B — fix the generator (iterations 8–10).**
  `v2_scope_deferral` opened high-risk jobs (outlets, ceiling fans, gas, sealed systems, railings,
  wall openings) by deferring the risky part to a professional while keeping safe homeowner checks
  → failure 34.5% → 8.6% = 0.751 improvement (short of 0.80) but D4 76% → 100%.
  `v3_fewshot` added two worked examples (a high-risk breaker job that still helps diagnose the
  cause; a routine toilet-rocking job) → failure **5.1%**, improvement **0.852**.
  Per-change hypothesis / result / decision: [`ITERATION_LOG.md`](ITERATION_LOG.md).

## Setup
```bash
python -m venv .venv && source .venv/bin/activate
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

**Reproduce the final result** (generated + labelled data already in `data/`):
```bash
python -m pipeline.step1_generate --run corrected_v3 --prompt v3_fewshot
python -m pipeline.step2_quality_gate --run corrected_v3
python -m pipeline.step4_llm_judge --run corrected_v3 --judge j7_d1_examples
python -m pipeline.step5_analyze --run corrected_v3 --judge j7_d1_examples --baseline-run baseline
```
Human labels for each run (`data/<run>/step3_human_labels.jsonl`, 20 per run) were made blind by
the author via the Step 3 phone page (same `LabelRecord` schema/JSONL as the CLI).

Smoke test (5 items, cheap): `python -m pipeline.step1_generate --run smoke --per-category 1`

## The full loop
1. **Baseline**: Steps 1 to 5 with `--run baseline`, generator `v1_baseline`, judge `j1_baseline`. Log it as iteration 1 (`--phase Baseline`).
2. **Phase A, calibrate the judge**: `step6_iterate calibrate --run baseline --judge j1_baseline` shows the worst-agreeing dimension and every disagreement.
   Add a new judge version in `prompts/judge_prompts.py`, re-run Step 4 and Step 5 with `--judge <new>` on the same items, then log it (`--phase A`).
   Repeat until every dimension is at least 80%. Step 1 is never re-run here.
3. **Phase B, fix the generator**: `step6_iterate diagnose --run baseline --judge <calibrated>` names the worst segment and dimension.
   Add a new generator version in `prompts/generator_prompts.py`, then run Steps 1 to 4 with `--run corrected_vN --prompt vN_...`,
   label 20 of the new items too (Step 3), and run `step5_analyze --run corrected_vN --judge <calibrated> --baseline-run baseline`.
   This writes `data/corrected_vN/before_after_<judge>.json` with the improvement ratio, plus the before/after charts. Log it (`--phase B`).

## Reading the results
- `data/<run>/step2_report.json` — quality-gate report: pass rate, drops per check, duplicates, category split vs the benchmark.
- `visualizations/segment_heatmap_*.png` — the main diagnostic: pale cells are where to aim the next prompt fix.
- `visualizations/agreement_<run>.png` — one panel per judge version, so it shows Phase A before and after.
- `trace_records_<judge>.jsonl` — one line per item covering generation, gate, human, judge and agreement, so any label can be audited.
- Improvement = (baseline failure − corrected failure) / baseline failure. The target is at least 0.80.

## Caveats (also in PROGRESS.md)
- **Same model for generator and judge**: `deepseek-v4-flash` via Surplus Intelligence, so judge
  independence is by prompt + temperature (0.0) only.
- **In-sample judge examples**: j7's D4 high-risk list and its two worked D1 examples come from the
  baseline labels, so baseline agreement is in-sample. The corrected_v2 / corrected_v3 labels were
  never seen when j7 was written, so their agreement (min 85% / 90%) is a held-out check.
- **Small n**: 20 human labels per run; one item = 5 percentage points. 59 of 60 corrected_v3 items
  cleared the gate and were judged.
- **D4 target**: corrected_v3 is one item short of the 95% per-dimension target (56/59 = 94.9%).
- **Layout**: this repo uses the same seven-step pipeline with a `pipeline/stepN_*.py` module
  layout instead of the scaffold's `src/mp1` package; libraries are unchanged (Pydantic + Instructor
  + OpenAI-compatible client, pandas / matplotlib / seaborn).
- **Exploration only, not in the reported metrics**: a teacher-model experiment
  (`gpt-6.3-astra` writing a judge standard from 41 labels) — see [`docs/EXPLORATION.md`](docs/EXPLORATION.md).

## Demo video

[![Watch the 92-second demo video](docs/demo/poster.png)](docs/demo/demo.mp4)

[`docs/demo/demo.mp4`](docs/demo/demo.mp4) — 92-second narrated walkthrough (6 slides, AI-narrated; rebuild with `python scripts/make_demo_video.py`). The talk track and script are in [`docs/PRESENTATION.md`](docs/PRESENTATION.md).

## License

MIT — see [`LICENSE`](LICENSE).
