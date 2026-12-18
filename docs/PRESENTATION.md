# MP1 — professor briefing & demo script

**Video:** [`demo/demo.mp4`](demo/demo.mp4) — 92 s, 6 slides, AI-narrated (edge-tts `en-US-BrianNeural`). Rebuild: `python scripts/make_demo_video.py`.

## One-liner

I built a synthetic-data pipeline that generates home-DIY repair Q&A, filters it with a Pydantic
schema + quality gate, labels 20 items per run by hand on a 6-dimension rubric, and scores them
with an LLM judge — then runs an eval loop that calibrates the judge (Phase A) and fixes the
generator prompt from the error analysis (Phase B). Baseline failure 34.5% → 5.1% after 10 logged
iterations, with judge–human agreement at 90–100% on every dimension.

## The pipeline in one breath

Generate (60 items, 5 categories, temp 0.9) → schema + quality gate (heuristics; 59/60 pass) →
human labels (20 blind, 6 dimensions, phone page with the same `LabelRecord` schema as the CLI) →
LLM judge (temp 0.0, structured output with one-sentence reasoning per dimension) → analysis
(per-dimension pass rates, human/judge agreement, segment heatmap, before/after + improvement
ratio) → iterate.

## Results

| Metric | Target | Baseline | Corrected (`corrected_v3`, `v3_fewshot`) |
|---|---|---|---|
| Overall failure rate (LLM judge) | baseline ≥ 15% | 34.5% | 5.1% |
| Improvement ratio | ≥ 80% | — | **0.852** |
| Overall pass rate (LLM judge) | ≥ 80% | 65.5% | 94.9% |
| Min human/LLM agreement | ≥ 80% per dim | 80% (D1, D3) | 90% (D4) |
| Schema pass rate | ≥ 95% | 100% | 100% |
| Items generated / human-labeled | ≥ 50 / ≥ 20 | 63 / 20 | 60 / 20 |

Human labels: 55% failure → 5% (1/20), improvement 0.909. Agreement (n=20): D1 100, D2 100,
D3 100, D4 90, D5 100, D6 100.

## Story in three beats

1. **Baseline.** Plain `v1_baseline` generator + `j1_baseline` judge. Judge failure 34.5%; agreement
   only 60% D4 / 65% D1 — the judge was too lenient. The failure heatmap pointed at D4 Scope
   (electrical, general home repair).
2. **Phase A — calibrate the judge (iterations 1–7, same 55 items).** Seven judge versions. What
   moved it: explicit high-risk job list; judge the opening recommendation, not the closing
   disclaimer; fence changes to the targeted dimension; finally two worked pass/fail examples from
   human labels after rule rewording plateaued at 70% on D1. Final `j7_d1_examples`: all six
   dimensions ≥ 80% on baseline.
3. **Phase B — fix the generator (iterations 8–10).** `v2_scope_deferral` (defer the risky part of
   high-risk jobs but keep safe checks) took D4 to 100% and failure to 8.6% = 0.751 improvement —
   close but below 0.80. `v3_fewshot` added two worked examples (a high-risk breaker job that still
   helps diagnose; a routine toilet-rocking job) → failure **5.1%**, improvement **0.852**. Done.

## Caveats I'll state up front

- Generator and judge are the **same model** (`deepseek-v4-flash` via Surplus), separated by prompt
  and temperature only.
- j7's worked examples and D4 risk list come from the **baseline** labels → baseline agreement is
  in-sample; corrected_v2/v3 labels were never seen by j7, so their agreement (min 85% / 90%) is a
  held-out check.
- **n = 20 labels per run** (1 item = 5 pp); 59/60 items judged on corrected_v3.
- **D4 per-dimension target**: 56/59 = 94.9% vs 95% — one item short (targets for the other 5
  dimensions all met; overall 94.9% ≥ 80% met; improvement 0.852 ≥ 0.80 met).
- Layout is a `pipeline/stepN_*.py` package instead of `src/mp1`; same libraries/thresholds.

## If asked "what next"

- v4: lift the last D4 item (stair-railing / ceiling-fixture answers) and re-measure.
- Held-out human labels on items never used in prompt writing.
- Teacher-model standard experiment (`docs/EXPLORATION.md`): `gpt-6.3-astra` wrote a codebook from
  all 41 labels and reached 90/100/100/98/98/100 on those labels in-sample. Would need a re-run
  under the new judge model; not used in the reported numbers.
- Demo video.

## Demo video script (~90 seconds)

1. **(10s)** "This is a synthetic-data + LLM-judge eval loop for home DIY repair Q&A: generate,
   gate, label, judge, analyse, fix."
2. **(15s)** Open `README.md` → results table. "Baseline failure 34.5%, final 5.1% — an 85%
   reduction. Agreement ≥ 90% on every dimension."
3. **(20s)** Show `visualizations/agreement_baseline.png` (or `agreement_corrected_v3.png`).
   "Phase A: seven judge versions took agreement from 60–65% on D4/D1 to ≥ 80% on all six. Rules
   plateaued at 70%; two worked examples did the rest."
4. **(20s)** Show `visualizations/segment_heatmap_baseline_j7_d1_examples.png` and
   `before_after_per_dimension.png`. "The heatmap pointed at D4 Scope. The generator fix deferred
   high-risk work and kept safe diagnostics — v2 got 0.75, v3 added two examples and cleared 0.80."
5. **(15s)** `ITERATION_LOG.md` — "Every prompt change has a hypothesis, result, decision, next
   step: 10 entries."
6. **(10s)** Caveats. "Same model for generator and judge; examples in-sample for baseline; n=20."

## Where to look

- `README.md` — results, charts, how to run.
- `ITERATION_LOG.md` — 10 entries.
- `data/corrected_v3/before_after_j7_d1_examples.json` — improvement + dimension table.
- `data/corrected_v3/step5_metrics_j7_d1_examples.json` — full metrics.
- `trace_records_j7_d1_examples.jsonl` — per-item audit trail.
- `docs/EXPLORATION.md` — teacher-model side experiment.
