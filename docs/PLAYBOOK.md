# Playbook: run this project, then repeat it in another domain

The method stays fixed. Only the domain content changes.
Finish one domain completely before starting the next, so there is a working example to copy.

## Part 1: Run a domain from start to finish
Do not move on until the "Continue when" column is true.

| # | Do | Who | Continue when |
|---|---|---|---|
| 1 | `python -m checks.selfcheck` | Anyone | Every line says PASS |
| 2 | Fill in `.env`, then `step1_generate --run smoke --per-category 1` | Anyone | 5 of 5 generated |
| 3 | Read those 5 items yourself | Human | They are on topic |
| 4 | Step 1 with `--run baseline --prompt v1_baseline` | Anyone | 60 items attempted |
| 5 | Step 2 on `baseline` | Anyone | Verdict is PASS, schema >= 95% |
| 6 | Step 3: label 20 or more items | **Human only** | 20 saved, with a note on each fail |
| 7 | Step 4 with `j1_baseline`, then Step 5 | Anyone | Baseline failure rate >= 15% |
| 8 | Log iteration 1 (`--phase Baseline`) | Anyone | Entry is in `ITERATION_LOG.md` |
| 9 | **Phase A:** fix the judge prompt, re-run Steps 4-5 on the same items, log it | Anyone | Agreement >= 80% on all 6 dimensions |
| 10 | **Phase B:** fix the generator prompt, re-run Steps 1-5 under a new run name, log it | Anyone, plus human labels | Failures down more than 80%, overall pass >= 80% |
| 11 | Commit the data, charts and iteration log | Anyone | At least 4 log entries |

README has the full commands.

### Rules that keep the result honest
1. **Label before running the judge,** so its scores can't influence the human.
2. **Never edit an old prompt version.** Add a new one.
3. **Never reuse a run name.** Labels point at items by id. Step 1 refuses to overwrite.
4. **Change one thing at a time,** aimed at the worst number in the data.
5. **Fix the judge before the generator.** Otherwise you optimise for a score nobody agrees with.
6. **Compare runs with the same judge version.**
7. **Don't change the gate between baseline and corrected runs.** That alone would move the failure rate.

### If it goes wrong
| Problem | Do |
|---|---|
| Gate says REGENERATE | Check `drops_per_check` and `category_distribution` in `step2_report.json`, fix the cause, use a new run name |
| Gate rejects items that look good | The rule is wrong, not the item. Fix it, add the item to `checks/examples.json`, rerun the self-check |
| Baseline fails less than 15% | There is too little to improve. Try a weaker model or harder sub-topics; don't loosen the target |
| Agreement stuck below 80% | Re-read your own labels on that dimension. The rubric wording may be unclear to both of you |

## Part 2: Move it to a new domain
### Check that the domain fits
All five should be yes:
1. Are there realistic questions with step-by-step answers?
2. Are there five natural categories?
3. Are there specific hazards or risks to name?
4. Is there a clear point where a professional is needed?
5. Can you personally tell a good answer from a bad one?

### Change only these files
| File | Change |
|---|---|
| `pipeline/config.py` | 5 categories with 6 sub-topics each |
| `pipeline/rubric.py` | What each of the 6 dimensions means |
| `pipeline/schemas.py` | Field descriptions, not field names |
| `prompts/generator_prompts.py` | Baseline prompt and category labels |
| `prompts/judge_prompts.py` | The dataset description in the first line |
| `pipeline/step2_quality_gate.py` | Word lists at the top; match the benchmark's shares to the new category names |
| `pipeline/step3_human_label.py`, `pipeline/step5_analyze.py` | Display labels |
| `checks/examples.json` | 5 good examples, and one bad change per check |

### Keep these the same
Field names, dimension names, thresholds, libraries, step order, and everything in "Rules" above.

### Order of work
1. Copy the repo and change the files above.
2. Search the code for leftover words from the old domain.
3. Write `checks/examples.json` by hand. **This is the step that finds bad gate rules.**
4. Run the self-check until it passes.
5. Go to Part 1.

## What we learned
| Found | Lesson |
|---|---|
| The gate rejected 10% of the instructor's approved answers, e.g. "Use caution when chiseling: always cut away from your body" | Test the gate on known-good items before trusting it |
| Restarting Step 1 deleted the previous run, even with no API key | Runs are never overwritten |
| Step 0 read 4,000 of the 5,000 benchmark rows | Check row counts against the source |
