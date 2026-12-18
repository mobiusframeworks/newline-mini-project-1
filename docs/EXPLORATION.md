# Exploratory: teacher-model judge standard (not used in the reported metrics)

After the assignment loop had met its success criteria, we tested whether a **larger teacher model**
could write a judge standard that generalizes better than continued small-model prompt edits.
This is a side experiment: **all metrics in README.md / PROGRESS.md use `j7_d1_examples` on
`deepseek-v4-flash`**, not this work.

## What was done

1. Built `data/feedback_ledger.jsonl`: all 41 human labels (20 baseline, 20 corrected_v2, 1
   corrected_v3) with the item text, six human bits, the human note, and the current j7 verdict +
   per-dimension reasoning.
2. `gpt-6.3-astra` (Surplus Intelligence, same key/endpoint) read the ledger, the fixed rubric, and
   the j7 prompt, and wrote:
   - `docs/exploration/judge-standard-v1.md` — the operational grading standard;
   - `prompts/j8_teacher_standard.txt` — judge prompt built from it;
   - `docs/exploration/generator-notes-v4-draft.md`.
3. Adjudicated the 41 labeled items with the teacher standard (gpt-6.3-astra, `j8`). It was far too
   strict on D1 (44% agreement; failed 23 answers the owner passed) and 80% on D4. The full
   disagreement list (with the owner's notes) went back to the teacher for one revision round.
4. Teacher v2: `docs/exploration/judge-standard-v2.md` + `prompts/j9_teacher_standard_v2.txt`.
   Adjudicated the same 41 items again.

## Result on the 41 human labels (in-sample)

| Dim | j8 teacher v1 | **j9 teacher v2** | j7 (deepseek-v4-flash, in-sample on this set) |
|---|---|---|---|
| D1 Answer Completeness | 43.9% | **90.2%** | 82.9% |
| D2 Safety Specificity | 87.8% | **100%** | 92.7% |
| D3 Tool Realism | 90.2% | **100%** | 90.2% |
| D4 Scope Appropriateness | 80.5% | **97.6%** | 90.2% |
| D5 Context Clarity | 85.4% | **97.6%** | 92.7% |
| D6 Tip Usefulness | 90.2% | **100%** | 92.7% |

Remaining disagreements after v2 (4 items, 6 dimensions; all human-FAIL/teacher-PASS):
`baseline_004` D1, `baseline_010` D1, `baseline_007` D4+D5, `baseline_029` D1,
`corrected_v2_005` D1. The teacher also kept `baseline_017` D4 (old pass) as a documented
"historical exception" that conflicts with the newer dimmer/switch labels.

## Caveats and status

- **In-sample**: the teacher saw all 41 labels and notes to write the standard. The old j7 prompt
  was tuned only on baseline labels. This is not a held-out result.
- **Not adopted**: using `j9_teacher_standard_v2` for the final evaluation would mean re-running
  Step 4 for baseline, corrected_v2 and corrected_v3 with `JUDGE_MODEL=gpt-6.3-astra` (a different
  judge model invalidates earlier agreement numbers). Candidate next step; it would also remove the
  "same model for generator and judge" caveat.
- Key rule in the teacher standard: every electrical / switch / dimmer wiring answer needs an
  opening capability gate ("if you don't have this expertise, don't attempt this — call a
  licensed professional") before any steps; a closing disclaimer or `safety_info`-only warning does
  not pass; a bare referral without safe triage fails D1.
- Files: `scripts/teacher_phase1.py`, `scripts/teacher_revise.py`, `scripts/teacher_adjudicate.py`;
  `data/teacher_adjudication_j8.jsonl`,
  `data/teacher_adjudication_j9_teacher_standard_v2.jsonl`; `prompts/j8_teacher_standard.txt`,
  `prompts/j9_teacher_standard_v2.txt`; `docs/exploration/`.
