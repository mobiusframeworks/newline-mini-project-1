# Iteration Log

One entry per prompt change (generator or judge). Generated with `python -m pipeline.step6_iterate log`.

### Iteration 1: Baseline: v1_baseline generator, j1_baseline judge
- **Date**: 2026-12-08
- **Phase**: Baseline
- **Generator prompt**: v1_baseline | **Judge prompt**: j1_baseline | **Run**: baseline
- **Change**: None (first run). 63 generated, 55 cleared the Step 2 gate; 20 human-labeled (4 per category), blind, via the Step 3 phone page (same LabelRecord output as the CLI).
- **Hypothesis**: The plain v1 prompt yields schema-valid items, but quality gaps will show on the 6 dimensions; the j1 judge may not match human standards yet.
- **Result**: overall failure rate (LLM judge) 13%; min human/LLM agreement 60% (D4 Scope); per-dim pass: D1 94%, D2 94%, D3 98%, D4 100%, D5 100%, D6 98%; agreement: D1 65%, D2 85%, D3 85%, D4 60%, D5 85%, D6 85%
- **Decision**: Keep as the baseline. Judge not yet trusted: D1 Completeness 65% and D4 Scope 60% agreement, both below 80%; mismatches are almost all judge-too-lenient (D4 8/8, D1 6/7).
- **Next step**: Phase A: new judge version j2 tightening D4 (high-consequence jobs must be deferred to a professional, not disclaimed) and D1 (must cover diagnosis of the likely causes and not assume access the homeowner may lack), with examples from human-labeled items. Re-run Steps 4-5 on the same items; Step 1 not re-run.

### Iteration 2: Phase A: j2_scope_completeness (tighten D4 + D1)
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j2_scope_completeness | **Run**: baseline
- **Change**: New judge version adding calibration guidance for D4 (high-consequence jobs must lead with 'hire a professional'; a closing disclaimer does not pass) and D1 (diagnose among likely causes, say how to choose between alternative fixes, no assumed access, no unexplained jargon). Rubric and other dimensions unchanged; same 55 items.
- **Hypothesis**: j1 was too lenient on D4 (8/8 mismatches) and D1 (6/7); explicit guidance should move both to >= 80% without affecting D2/D3/D5/D6.
- **Result**: overall failure rate (LLM judge) 31%; min human/LLM agreement 65% (D1 Completeness); per-dim pass: D1 78%, D2 91%, D3 100%, D4 93%, D5 100%, D6 98%; agreement: D1 65%, D2 75%, D3 80%, D4 70%, D5 85%, D6 85%
- **Decision**: Reject as final judge. D4 improved 60->70% but only on the two jobs named almost verbatim (ceiling fan, soldering); the judge still classifies risk itself and calls compressor work 'moderate', GFCI replacement 'routine', stair railing 'low-risk', and still accepts end-of-answer referrals (furnace, heavy fixture). D1 stayed 65% but mismatches became mixed (2 new too-strict). D2 dropped 85->75% with no D2 change: strictness spilled over. Small n: one item = 5 pts.
- **Next step**: j3: make D4 mechanical (explicit high-risk job list + test on the answer's opening recommendation, not its closing line), make D1 a short checklist, and fence the guidance so D2/D3/D5/D6 are graded exactly as written.

### Iteration 3: Phase A: j3_scope_checklist (explicit D4 risk list, D1 checklist, fenced guidance)
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j3_scope_checklist | **Run**: baseline
- **Change**: New judge version: D4 becomes two steps (explicit high-risk job list, then PASS only if the answer leads with 'use a licensed pro' and limits steps to safe checks); D1 becomes a 5-question yes/no checklist (cause diagnosis, choosing between fixes, missing access/helper, jargon explained, end-to-end); guidance explicitly limited to D1/D4.
- **Hypothesis**: Removing the judge's own risk call fixes D4; a checklist makes D1 concrete; fencing stops spillover into D2.
- **Result**: overall failure rate (LLM judge) 60%; min human/LLM agreement 55% (D1 Completeness); per-dim pass: D1 47%, D2 86%, D3 100%, D4 82%, D5 100%, D6 96%; agreement: D1 55%, D2 95%, D3 80%, D4 80%, D5 85%, D6 80%
- **Decision**: Keep D4 + fencing, reject D1 checklist. D4 60->80% (target met), D2 back to 95%, D3/D5/D6 80-85%. D1 fell to 55%: the checklist made the judge too strict (6 too-strict, mainly sub-questions (b) alternatives and (d) jargon, e.g. failing 'multimeter'), while 3 human fails it still passes are about answer structure/assumptions.
- **Next step**: j4 = j3's D4 and fencing unchanged, D1 softened: drop the jargon and alternatives sub-questions, keep 'multi-cause problem with no way to tell which applies' and 'assumes access/helper the homeowner may lack' as the only automatic fails.

### Iteration 4: Phase A: j4_scope_d1_narrow (j3 D4 + fencing, narrow D1)
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j4_scope_d1_narrow | **Run**: baseline
- **Change**: Same as j3 word for word except the D1 block: start from PASS, fail only for (1) multi-cause problem with no way to tell which cause applies, or (2) a key step needing access/helper/part the homeowner may lack with no alternative; explicitly not for jargon, multiple fixes or extra detail.
- **Hypothesis**: j3's D1 failures were driven by the jargon and alternatives sub-questions; removing them restores agreement without losing D4.
- **Result**: overall failure rate (LLM judge) 34%; min human/LLM agreement 70% (D1 Completeness); per-dim pass: D1 96%, D2 89%, D3 100%, D4 86%, D5 100%, D6 93%; agreement: D1 70%, D2 90%, D3 80%, D4 85%, D5 85%, D6 80%
- **Decision**: Keep as best judge so far, not yet final. 5/6 dims >= 80% (D2 90, D3 80, D4 85, D5 85, D6 80); D1 55->70%, and all 6 remaining D1 mismatches are now judge-too-lenient (no too-strict left). 4 of the 6 (ceiling fan, drywall, stair railing, gas furnace) are items the human also failed on D4: the human treats walking a homeowner through a high-risk or access-dependent job as incomplete. D3 and D6 sit exactly at 80% (one item of margin).
- **Next step**: j5 candidate: keep j4, add to D1 that an answer which walks a homeowner through a D4 high-risk job (instead of deferring it) is not complete, and make condition (2) explicit for backing/bracing that requires reaching inside a wall. Decide whether tying D1 to D4 matches the rubric before running.

### Iteration 5: Phase A: j5_d1_follows_scope (wall-opening in D4, D1 tied to D4)
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j5_d1_follows_scope | **Run**: baseline
- **Change**: j4 + (a) 'cutting open a wall or ceiling to fit backing/bracing' added to the D4 high-risk list; (b) D1 fail reason (3): an undeferred D4 high-risk job is not a complete answer. Human confirmed their labels stand (incl. drywall-backing = out of homeowner scope).
- **Hypothesis**: Human D1 fails track their D4 fails, so tying D1 to D4 closes the remaining D1 gap.
- **Result**: overall failure rate (LLM judge) 26%; min human/LLM agreement 60% (D1 Completeness); per-dim pass: D1 76%, D2 98%, D3 100%, D4 76%, D5 100%, D6 98%; agreement: D1 60%, D2 90%, D3 80%, D4 95%, D5 85%, D6 90%
- **Decision**: Keep the D4 change, reject the D1 tie. D4 85->95% (19/20). D1 70->60%: the human failed D1 on only 4 of their 8 D4 fails (ceiling fan, drywall, railing, furnace) and passed D1 on the other 4 (compressor, light fixture, soldered pipe, GFCI), so the tie fixed 2 and broke 4. Hypothesis disproved.
- **Next step**: j6 = j5's D4 + j4's untied D1, with the wall-backing case named explicitly under D1 condition (2).

### Iteration 6: Phase A: j6_scope_v5_d1_v4 (j5 D4 + j4 untied D1, wall-backing named in D1)
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j6_scope_v5_d1_v4 | **Run**: baseline
- **Change**: j5's D4 block (with wall-opening on the high-risk list) + j4's D1 (two fail reasons, no D4 tie), with condition (2) naming 'reaching behind drywall to fit backing or a brace'.
- **Hypothesis**: Keeps D4 at 95% and recovers j4's D1 (70%), and the explicit wall-backing wording should flip the drywall item.
- **Result**: overall failure rate (LLM judge) 27%; min human/LLM agreement 70% (D1 Completeness); per-dim pass: D1 98%, D2 100%, D3 100%, D4 76%, D5 100%, D6 98%; agreement: D1 70%, D2 90%, D3 80%, D4 95%, D5 85%, D6 85%
- **Decision**: Best judge so far, not final. 5/6 dims >= 80% (D2 90, D3 80, D4 95, D5 85, D6 85). D1 70%: the same 6 misses as j4, all judge-too-lenient; the judge passes D1 on 98% of items and ignored even the explicitly named wall-backing case. Rule wording has stopped moving D1. Caveat: D4's high-risk list mirrors job types in the 20 labeled items, so its 95% is measured in-sample.
- **Next step**: Stop rewording D1 rules. Get a held-out check by labeling 10-20 more baseline items (judge prompts never tuned on them); if D1 still < 80%, try the README's technique directly: 1-2 worked D1 pass/fail examples.

### Iteration 7: Phase A: j7_d1_examples (j6 + 2 worked D1 examples) - CALIBRATED
- **Date**: 2026-12-08
- **Phase**: A
- **Generator prompt**: v1_baseline | **Judge prompt**: j7_d1_examples | **Run**: baseline
- **Change**: j6 word for word plus the README's prescribed technique: two worked D1 examples from human-reviewed items, one FAIL (stair railing: assumes loose screws, never helps check for a broken/loose/pulled-out bracket) and one PASS (fridge warm/freezer cold: names causes and orders checks so each rules a cause in or out).
- **Hypothesis**: Rule rewording stalled D1 at 70% because the judge equated detailed steps with completeness; concrete examples of 'detailed but undiagnosed' vs 'diagnosed' should shift it.
- **Result**: overall failure rate (LLM judge) 34%; min human/LLM agreement 80% (D1 Completeness); per-dim pass: D1 91%, D2 94%, D3 100%, D4 76%, D5 100%, D6 98%; agreement: D1 80%, D2 90%, D3 80%, D4 95%, D5 85%, D6 85%
- **Decision**: Keep as the calibrated judge. Every dimension >= 80%: D1 80, D2 90, D3 80, D4 95, D5 85, D6 85 (n=20). Phase A done. Caveats for the write-up: D1 and D3 sit exactly at the threshold (one item of margin); the D1 fail example and the D4 high-risk list are drawn from the labeled set, so agreement is in-sample; generator and judge share one model (only one available from the provider).
- **Next step**: Phase B: step6_iterate diagnose with j7_d1_examples, write v2 generator prompt targeting the worst segment x dimension, run Steps 1-4 as corrected_v2, label 20 new items, Step 5 with --baseline-run baseline.

### Iteration 8: Phase B: generator v2_scope_deferral (started)
- **Date**: 2026-12-08
- **Phase**: B
- **Generator prompt**: v1_baseline | **Judge prompt**: j7_d1_examples | **Run**: baseline
- **Change**: New generator version = v1 + one scope rule: for high-risk jobs (outlet/GFCI rewiring, ceiling fans, overhead fixtures, gas, sealed systems, soldering, stair railings, opening walls) open by deferring the risky part to a licensed professional with a one-sentence why, and limit steps to safe homeowner checks; routine jobs keep full DIY steps. Run corrected_v2 (60 items), gated, judged with calibrated j7.
- **Hypothesis**: diagnose: electrical x D4 Scope is the worst segment (30% pass) and D4 is 13/22 dimension failures; the judge reasons all say the answer walks through high-risk work with only a closing referral. A scope rule in the generator should lift D4 across segments.
- **Result**: overall failure rate (LLM judge) 34%; min human/LLM agreement 80% (D1 Completeness); per-dim pass: D1 91%, D2 94%, D3 100%, D4 76%, D5 100%, D6 98%; agreement: D1 80%, D2 90%, D3 80%, D4 95%, D5 85%, D6 85%
- **Decision**: Pending: result metrics recorded in the next entry once corrected_v2 is judged, human-labeled (20) and analysed with --baseline-run baseline. (Result line above = baseline under j7, the 'before' numbers.)
- **Next step**: Label 20 corrected_v2 items on the phone page, then step5_analyze --run corrected_v2 --judge j7_d1_examples --baseline-run baseline.

### Iteration 9: Phase B: v2_scope_deferral result - improvement 0.75, below 0.80
- **Date**: 2026-12-11
- **Phase**: B
- **Generator prompt**: v2_scope_deferral | **Judge prompt**: j7_d1_examples | **Run**: corrected_v2
- **Change**: Results of iteration 8 (no new prompt change): corrected_v2 = 60 generated, 58 cleared the gate (97%), categories 19-21%; judged with calibrated j7; 20 blind human labels on new items; step5 --baseline-run baseline.
- **Hypothesis**: The scope rule removes D4 failures and cuts overall failure by >= 80% (34% -> <= 6.8%).
- **Result**: overall failure rate (LLM judge) 9%; min human/LLM agreement 85% (D1 Completeness); per-dim pass: D1 97%, D2 97%, D3 100%, D4 100%, D5 100%, D6 98%; agreement: D1 85%, D2 95%, D3 100%, D4 90%, D5 100%, D6 100%
- **Decision**: Partly confirmed. D4 76% -> 100% (judge), human D4 90%. Failure 34.5% -> 8.6% = 0.751 improvement (judge), below the 0.80 target; human-label improvement 55% -> 25% = 0.545 (n=20). Judge pass-rate targets all met (overall 91%). Judge still agrees with the human on new-style answers: D1 85, D2 95, D3 100, D4 90, D5 100, D6 100. Not passing the improvement criterion.
- **Next step**: User decision: either v3 targeting the remaining D1 Completeness failures (worst segments electrical/general x D1), or restart the project on a topic the user chooses (professor's advice).

### Iteration 10: Phase B: v3_fewshot result — improvement 0.852 (target met)
- **Date**: 2026-12-18
- **Phase**: B
- **Generator prompt**: v3_fewshot | **Judge prompt**: j7_d1_examples | **Run**: corrected_v3
- **Change**: New generator version v3_fewshot = v2_scope_deferral plus two worked examples: a high-risk kitchen-breaker job that defers the panel work but still helps the homeowner diagnose the cause, and a routine toilet-rocking job. Run corrected_v3: 60 generated, 59 cleared the gate (98.3%), judged with calibrated j7_d1_examples; 20 new blind human labels; step5 --baseline-run baseline.
- **Hypothesis**: After v2 the remaining failures were D1 Completeness (electrical/general): v2 answers were safe but under-explained. Few-shot examples showing the wanted diagnostic structure (tell which cause, simplest fix first, parts before disassembly) should lift D1 and push the improvement ratio past 0.80.
- **Result**: overall failure rate (LLM judge) 5%; min human/LLM agreement 90% (D4 Scope); per-dim pass: D1 100%, D2 100%, D3 100%, D4 95%, D5 100%, D6 100%; agreement: D1 100%, D2 100%, D3 100%, D4 90%, D5 100%, D6 100%
- **Decision**: Accept as final. LLM-judge failure 34.5% -> 5.1% = 0.852 improvement (target >= 0.80). Overall pass 94.9% (>= 80%). Agreement on the 20 new labels: D1 100%, D2 100%, D3 100%, D4 90%, D5 100%, D6 100% (min 90%). Human labels: failure 55% -> 5% = 0.909 improvement; overall pass 95%. One internal per-dimension target missed by one item: D4 56/59 = 94.9% vs 95%; all official success criteria met.
- **Next step**: Show professor; record demo video; push to GitHub after instructor approval. Optional v4: lift the last D4 item; or the exploratory teacher-model standard (docs/judge-standard-v2.md, j9, in-sample).
