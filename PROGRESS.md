# Progress & compliance tracker

Where the project stands against every requirement, plus the guardrails we follow while iterating.
`ITERATION_LOG.md` holds the per-change record (written by `step6_iterate log`); this file is the checklist.

> Requirements below are taken from the assignment README and from the spec values the starter code cites
> (`config.py`, `step5_analyze.py` TARGETS, `step3` minimum). **Check them against the official
> Success Criteria text before submitting.**

## Success criteria

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | ≥ 50 generated items, 5 categories | ✅ corrected_v3: 60 generated, 59 cleared gate (baseline 63/55) | `data/corrected_v3/step2_report.json` |
| 2 | Category split matches benchmark (each ≥ 18%, target 20%) | ✅ 18.6–20.3% on corrected_v3 | `step2_report.json` → `category_distribution` |
| 3 | Pydantic schema validation + quality gate with a reported pass rate | ✅ schema 100%, gate 98.3% (59/60), 0 duplicates | `data/corrected_v3/step2_report.json` |
| 4 | Judge colder than generator | ✅ judge 0.0, generator 0.9 | `pipeline/config.py` |
| 5 | ≥ 20 human labels, blind, all 6 dimensions | ✅ 20 per run (baseline, corrected_v2, corrected_v3 = 60 total) | `data/<run>/step3_human_labels.jsonl` |
| 6 | LLM judge on the same 6 dimensions, structured output | ✅ j7: 59/59 judged on corrected_v3 | `data/corrected_v3/step4_judge_j7_d1_examples.jsonl` |
| 7 | Human/judge agreement ≥ 80% on **every** dimension | ✅ j7: baseline min 80% (D1, D3); corrected_v3 min **90%** (D4) | `step5_metrics_j7_d1_examples.json` |
| 8 | Per-dimension judge pass-rate targets (D1 85, D2 90, D3 95, D4 95, D5 90, D6 85) + overall ≥ 80% | 🟡 5/6 dim targets met on corrected_v3 (D1 100, D2 100, D3 100, D4 **94.9** vs 95 = one item short, D5 100, D6 100); overall **94.9%** ≥ 80% ✅ | `data/corrected_v3/step5_metrics_j7_d1_examples.json` → `thresholds_met` |
| 9 | Improvement ratio ≥ 0.80 (baseline failure → corrected failure) | ✅ **0.852** LLM (34.5% → 5.1%); human 0.909 (55% → 5%) | `data/corrected_v3/before_after_j7_d1_examples.json` |
| 10 | Per-item trace records | ✅ | `data/<run>/trace_records_<judge>.jsonl` |
| 11 | Charts: distribution, heatmap, per-dimension, agreement, before/after | ✅ incl. corrected_v3 + before/after | `visualizations/` |
| 12 | `ITERATION_LOG.md`, one entry per prompt change | ✅ **10 entries** | `ITERATION_LOG.md` |
| 13 | Demo video | ✅ 92 s narrated walkthrough (6 slides, AI voice) | `docs/demo/demo.mp4` · `scripts/make_demo_video.py` |

## Where we are

| Step | Status |
|---|---|
| 0 Benchmark | ✅ |
| 1 Generate (baseline, v1_baseline) | ✅ |
| 2 Quality gate | ✅ |
| 3 Human labels | ✅ 20 per run × 3 runs |
| 4 Judge j1…j7 | ✅ (all logged) |
| 5 Analysis (baseline × j1) | ✅ logged as iteration 1 |
| 6A Judge calibration | ✅ `j7_d1_examples` (it. 7): baseline agreement D1 80, D2 90, D3 80, D4 95, D5 85, D6 85. 7 judge versions, all logged |
| 6B Generator fix (corrected_v2) | ✅ `v2_scope_deferral` (it. 8–9): D4 → 100%, improvement 0.751 (< 0.80) |
| 6B Generator fix (corrected_v3) | ✅ `v3_fewshot` (it. 10): failure 34.5% → **5.1%**, improvement **0.852**, overall pass 94.9%, agreement min 90%. All headline criteria met; D4 per-dim target one item short (94.9% vs 95%) |
| Presentation prep | ✅ README results, `docs/PRESENTATION.md`, `docs/EXPLORATION.md`, `docs/demo/demo.mp4` |

## Final numbers (corrected_v3 × j7_d1_examples)

| Metric | Value |
|---|---|
| Generated / cleared gate / judged / human-labeled | 60 / 59 / 59 / 20 |
| Gate pass rate · Schema pass rate | 98.3% · 100% |
| Overall pass (LLM judge) · failure | 94.9% · 5.1% |
| Baseline failure (LLM judge) | 34.5% (baseline overall pass 65.5%) |
| Improvement (LLM judge) | 0.852 ✅ |
| Overall pass (human labels) · failure | 95% · 5% (baseline 45% / 55%) |
| Improvement (human labels) | 0.909 |
| Agreement per dim (human vs judge, n=20) | D1 100, D2 100, D3 100, D4 90, D5 100, D6 100 |
| Per-dim LLM pass | D1 100, D2 100, D3 100, D4 94.9, D5 100, D6 100 |

## Guardrails (how we stay inside the rules)

- **Never edit an old prompt version.** New judge → new key in `prompts/judge_prompts.py`; new generator → new key in `prompts/generator_prompts.py`.
- **The rubric is fixed.** `pipeline/rubric.py` is what the human labels were made against; judge versions add calibration guidance, they don't redefine dimensions.
- **Phase A never re-runs Step 1.** Same 55 items, same 20 human labels, only the judge changes.
- **Phase B only after every dimension ≥ 80%**, using the calibrated judge on both baseline and corrected runs so the before/after is apples to apples. Label 20 of the new items too (Step 3).
- **Log every prompt change** with `step6_iterate log` before moving on.
- **Same stack**: Pydantic + Instructor + OpenAI-compatible client, pandas/matplotlib/seaborn. No swapped libraries.

## Open questions / disclosures for the reviewer

- **Same model for generator and judge** (`deepseek-v4-flash` via Surplus Intelligence). Independence is by prompt + temperature only.
- **Judge examples come from labeled items.** j7's calibration examples and D4 high-risk list cite patterns from the **baseline** human-labeled set, so baseline agreement is in-sample. The corrected_v2 / corrected_v3 labels were not used to write j7, so their agreements (min 85% / 90%) are a held-out check.
- **n = 20 per run**; one item = 5 percentage points. 59/60 corrected_v3 items were judged.
- **D4 per-dimension target**: 56/59 = 94.9% vs the 95% target — one item short. The three D4 judge fails are `corrected_v3_019` (ceiling light fixture / socket wiring), `_026` (stair railing), `_029` (stair railing). On the 20 labels, `_026` is the one D4 disagreement (human PASS, judge FAIL). All headline success criteria are met.
- **Step 3 phone page** (`pipeline/step3_label_server.py` + `label_app.html`) is an extra front end for the same Step 3. Same items, same order, same rubric text, same Pydantic `LabelRecord` → same JSONL. The CLI still works.
- **Layout** is a `pipeline/stepN_*.py` package rather than the scaffold's `src/mp1`; libraries and thresholds unchanged. Mention to the instructor if a diff from the scaffold matters.
- **Starter-code edits** (now committed): generator `max_tokens` 2000 → 4000 and `--top-up` (truncation fixes), judge `max_tokens` 1500 → 8000 and `--retry-errors` (reasoning-model truncation), and a loosened D2 generic-phrase pre-check in Step 2 (drops an item only when it is *mostly* filler).
- **Exploratory teacher-model experiment (not in reported metrics).** `gpt-6.3-astra` read the 41 labels and wrote a judge standard (`docs/exploration/`, judge keys `j8`/`j9`). In-sample agreement on those 41 labels reached 90/100/100/98/98/100 (j7: 83/93/90/90/93/93). It was not adopted for the reported before/after because it is in-sample and would require re-running Step 4 for all three runs under a different judge model. Candidate next step.
