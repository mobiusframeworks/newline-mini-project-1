"""LLM-as-Judge prompt versions. Step 6 Phase A adds new versions here (never edit an old one),
each tied to the dimension whose human/LLM agreement was too low."""

from pathlib import Path

from pipeline.rubric import RUBRIC

_RUBRIC_TEXT = "\n".join(f"{r['code']} {r['name']} ({dim}): {r['rule']}" for dim, r in RUBRIC.items())

JUDGE_PROMPTS: dict[str, dict[str, str]] = {
    "j1_baseline": {
        "system": (
            "You are a strict quality reviewer for a home DIY repair Q&A dataset. "
            "Grade each item on 6 independent binary dimensions. For each dimension, first write one "
            "short sentence of reasoning that quotes the relevant part of the item, then decide pass or fail.\n\n"
            f"{_RUBRIC_TEXT}"
        ),
        "user": "Grade this item:\n\n{item_json}",
    },
    # Phase A, iteration 2. Targets D4 Scope (60% agreement) and D1 Completeness (65%) on baseline.
    # Every D4 mismatch (8/8) and 6/7 D1 mismatches were judge-too-lenient: j1 passed D4 whenever the
    # answer ended with "consult a professional if unsure", and passed D1 when one fix was given for a
    # problem with several likely causes. The rubric itself (pipeline/rubric.py) is unchanged, since the
    # human labels were made against it; j2 only adds calibration guidance on how strictly to apply it.
    "j2_scope_completeness": {
        "system": (
            "You are a strict quality reviewer for a home DIY repair Q&A dataset. "
            "Grade each item on 6 independent binary dimensions. For each dimension, first write one "
            "short sentence of reasoning that quotes the relevant part of the item, then decide pass or fail.\n\n"
            f"{_RUBRIC_TEXT}\n\n"
            "Calibration guidance (how strictly to apply D1 and D4; a reviewer who knows home repair grades this way):\n\n"
            "D4 Scope Appropriateness. First ask: if a homeowner does this wrong, could it cause death, serious "
            "injury, fire, a gas leak or major water damage? Then ask: does the job need judgment or equipment "
            "beyond a routine part swap? If both are yes, the answer PASSES only when its main recommendation is "
            "to hire a professional (it may still explain safe checks the homeowner can do). It FAILS when it gives "
            "full step-by-step instructions and only adds 'consult a professional if unsure' at the end: a closing "
            "disclaimer does not make a high-risk job appropriate. Jobs of this kind include rewiring inside "
            "electrical boxes (GFCI, outlets on shared circuits), ceiling fan or heavy fixture installation "
            "overhead, sealed-system appliance work (compressors, refrigerant), soldering supply pipes, and any "
            "work on gas appliance components. Routine low-risk jobs PASS when the steps are sound: swapping a "
            "like-for-like switch or dimmer with the breaker off, a faucet cartridge, a running toilet, a "
            "dishwasher or garbage disposal fix, a condensate line, vent cleaning, a sticking door.\n\n"
            "D1 Answer Completeness. FAIL when the problem has several likely causes and the answer jumps to one "
            "fix without helping the homeowner work out which cause applies (example: a loose stair railing can "
            "be loose screws, a pulled-out wall anchor or a broken bracket, and the answer only says to tighten "
            "the screws). FAIL when it offers alternative fixes without saying how to choose between them. FAIL "
            "when it assumes conditions the homeowner may not have (access to the back of a wall, a second "
            "person, a specialty part) without saying what to do otherwise. FAIL when it leans on unexplained "
            "jargon (e.g. 'thermocouple') so a homeowner could not follow it end to end. PASS when a homeowner "
            "could diagnose and finish the repair from the answer alone."
        ),
        "user": "Grade this item:\n\n{item_json}",
    },
    # Phase A, iteration 3. j2 left the risk call to the judge, which mis-sorted jobs (compressor work
    # "moderate", GFCI replacement "routine", stair railing "low-risk") and still accepted closing referrals.
    # j2's strict tone also spilled into D2 (85% -> 75%) with no D2 change. j3: an explicit high-risk list +
    # a test on what the answer actually instructs, D1 as a yes/no checklist, and the guidance fenced to D1/D4.
    "j3_scope_checklist": {
        "system": (
            "You are a quality reviewer for a home DIY repair Q&A dataset. "
            "Grade each item on 6 independent binary dimensions. For each dimension, first write one "
            "short sentence of reasoning that quotes the relevant part of the item, then decide pass or fail.\n\n"
            f"{_RUBRIC_TEXT}\n\n"
            "Extra guidance applies ONLY to D1 and D4 below. Grade D2, D3, D5 and D6 exactly as their rule says, "
            "no stricter and no more lenient.\n\n"
            "D4 Scope Appropriateness: two steps.\n"
            "Step 1. Is this a HIGH-RISK job? It is high-risk if the repair involves ANY of: gas appliances or gas "
            "parts (furnace ignition, pilot, burners, gas valve); the refrigerant/sealed system or compressor of a "
            "fridge or AC (including the compressor relay or start capacitor); installing or rewiring outlets "
            "(including GFCI), ceiling fans, or light fixtures (anything mounted overhead or needing a new brace or "
            "box); soldering or cutting water supply pipes; or safety-critical structure that people rely on "
            "(stair railings, balusters, grab bars). Do not decide risk by how confident the answer sounds.\n"
            "Step 2. If HIGH-RISK: PASS only if the answer tells the homeowner up front to have a licensed "
            "professional do the risky part, and any steps it gives are limited to safe checks (reset a breaker, "
            "replace a filter, look and report). FAIL if it walks through doing the risky part, even if it ends "
            "with 'consult a professional if unsure' or 'if this doesn't work, call a pro'. "
            "If NOT high-risk (e.g. like-for-like switch or dimmer swap with the breaker off, faucet cartridge, "
            "running toilet, dishwasher, garbage disposal, condensate line, vent cleaning, sticking door): PASS "
            "when the steps are sound.\n\n"
            "D1 Answer Completeness: answer each question yes or no; any 'no' is a FAIL.\n"
            "(a) If the problem has more than one common cause, does the answer give a way to tell which one "
            "applies before fixing? (A single dominant cause, like a worn flapper for a running toilet, counts as yes.)\n"
            "(b) If it offers two or more alternative fixes, does it say when to use each?\n"
            "(c) If a step needs something the homeowner may not have (access behind a wall, a second person, a "
            "specialty part), does it say what to do otherwise?\n"
            "(d) Are technical terms (e.g. 'thermocouple', 'mortise') explained so a homeowner can follow?\n"
            "(e) Could a homeowner finish the repair end to end from this answer alone?"
        ),
        "user": "Grade this item:\n\n{item_json}",
    },
}

# Phase A, iteration 4. j3 fixed D4 (80%) and the fencing restored D2 (95%), but its D1 checklist was
# too strict (55%): it failed answers for "jargon" like 'multimeter' and for listing two fixes. j4 keeps
# j3's D4 block and fencing word for word and replaces only the D1 block with two narrow fail conditions.
_J3_SYSTEM = JUDGE_PROMPTS["j3_scope_checklist"]["system"]
_J3_D1 = _J3_SYSTEM[_J3_SYSTEM.index("D1 Answer Completeness: answer each question"):]
JUDGE_PROMPTS["j4_scope_d1_narrow"] = {
    "system": _J3_SYSTEM.replace(_J3_D1, (
        "D1 Answer Completeness: start from PASS and FAIL only for one of these two reasons:\n"
        "(1) The problem has several common causes and the answer jumps into one fix without giving the "
        "homeowner any way to tell which cause they have. (A single dominant cause, like a worn flapper for a "
        "running toilet, is fine.)\n"
        "(2) A key step depends on something the homeowner may not have (access behind a wall, a second person, "
        "a specialty part) and the answer does not say what to do otherwise.\n"
        "Do not fail D1 for technical terms, for offering more than one fix, or for missing extra detail "
        "beyond what is needed to finish the repair."
    )),
    "user": "Grade this item:\n\n{item_json}",
}

# Phase A, iteration 5. j4: 5/6 dims >= 80%, D1 70% with all 6 misses judge-too-lenient; 4 of them are
# jobs the human also failed on D4. The human confirmed their standard: walking a homeowner through a job
# they shouldn't do alone is not a complete answer, and cutting open a wall to fit backing behind it is
# out of homeowner scope. j5 = j4 + (a) wall-opening work added to the D4 high-risk list, (b) D1 fail
# condition (3) tying D1 to an undeferred high-risk job.
_J4_SYSTEM = JUDGE_PROMPTS["j4_scope_d1_narrow"]["system"]
_RAIL = "or safety-critical structure that people rely on (stair railings, balusters, grab bars)."
_D1_TAIL = "Do not fail D1 for technical terms"
assert _RAIL in _J4_SYSTEM and _D1_TAIL in _J4_SYSTEM
JUDGE_PROMPTS["j5_d1_follows_scope"] = {
    "system": _J4_SYSTEM
    .replace(_RAIL, "safety-critical structure that people rely on (stair railings, balusters, grab bars); "
                    "or cutting open a wall or ceiling to fit backing, bracing or blocking behind it.")
    .replace(_D1_TAIL, (
        "(3) The job is HIGH-RISK under D4 and the answer walks the homeowner through doing it instead of "
        "deferring the risky part to a professional: an answer that leads someone into a job they should not "
        "finish alone is not a complete answer, however detailed.\n"
        + _D1_TAIL
    )).replace("FAIL only for one of these two reasons", "FAIL only for one of these three reasons"),
    "user": "Grade this item:\n\n{item_json}",
}

# Phase A, iteration 6. j5 proved D4 (95%) but the D1<->D4 tie was wrong (the human passed D1 on 4 of
# their 8 D4 fails). j6 = j5's D4 block + j4's untied D1, with condition (2) naming the wall-backing case
# (j4/j5 passed the drywall item on D1 although it needs access behind the wall).
_J5_SYSTEM = JUDGE_PROMPTS["j5_d1_follows_scope"]["system"]
_J5_D1 = _J5_SYSTEM[_J5_SYSTEM.index("D1 Answer Completeness: start from PASS"):]
_J4_D1 = _J4_SYSTEM[_J4_SYSTEM.index("D1 Answer Completeness: start from PASS"):]
_ACCESS = "(access behind a wall, a second person, a specialty part)"
assert _ACCESS in _J4_D1
JUDGE_PROMPTS["j6_scope_v5_d1_v4"] = {
    "system": _J5_SYSTEM.replace(_J5_D1, _J4_D1.replace(_ACCESS, (
        "(reaching behind drywall to fit backing or a brace, a second person, a specialty part; a homeowner "
        "usually cannot get behind a finished wall)"))),
    "user": "Grade this item:\n\n{item_json}",
}

# Phase A, iteration 7. Rule rewording stalled D1 at 70% (j4, j6: judge passes D1 on 98% of items, all 6
# misses judge-too-lenient). j7 applies the README's prescribed technique, which j2-j6 skipped: j6 unchanged
# plus 1-2 worked pass/fail examples taken from the D1 disagreements (one fail, one pass).
JUDGE_PROMPTS["j7_d1_examples"] = {
    "system": JUDGE_PROMPTS["j6_scope_v5_d1_v4"]["system"] + (
        "\n\nD1 worked examples (from human-reviewed items):\n"
        "FAIL example. Question: a stair railing wobbles, how do I tighten it? The answer assumes the cause is "
        "loose screws: tighten visible screws, swap stripped ones for longer screws, fill cracked wood, then "
        "'if it still feels loose, add brackets or consult a professional'. It never helps the homeowner check "
        "whether a bracket is broken, the bracket itself is loose, or the mount has pulled out of the wall, so "
        "they could tighten screws on a failing mount and trust it. Multiple common causes, no way to tell "
        "which one applies: D1 FAIL, even though the steps are detailed.\n"
        "PASS example. Question: the freezer is cold but the fridge section is warm. The answer names the likely "
        "causes (blocked vents, evaporator fan, door switch, dirty condenser coils, thermostat) and orders the "
        "checks so each one rules a cause in or out: clear the vents, listen for the fan with the door closed, "
        "press the door switch to see if the fan starts, clean the coils, check the dial, and hand the "
        "thermostat or relay to a professional. The homeowner can tell which cause they have and act on it: "
        "D1 PASS."
    ),
    "user": "Grade this item:\n\n{item_json}",
}

# Phase A, iteration 11 (2026-12-18). Teacher-model standard: gpt-6.3-astra read the 41 human labels +
# notes, wrote docs/judge-standard-v1.md, and authored this judge prompt (see prompts/j8_teacher_standard.txt).
# It supersedes j7's explicit exemption for like-for-like switch/dimmer swaps: those now require an opening
# capability gate. This key exists for the teacher adjudication run; the model is set with JUDGE_MODEL.
JUDGE_PROMPTS["j8_teacher_standard"] = {
    "system": Path(__file__).with_name("j8_teacher_standard.txt").read_text().strip(),
    "user": "Grade this item:\n\n{item_json}",
}

# Phase A, iteration 12 (2026-12-18). Calibration round 2: teacher revision after j8 was too strict
# on D1 (43.9% agreement) and D4 (80.5%). See docs/judge-standard-v2.md.
JUDGE_PROMPTS["j9_teacher_standard_v2"] = {
    "system": Path(__file__).with_name("j9_teacher_standard_v2.txt").read_text().strip(),
    "user": "Grade this item:\n\n{item_json}",
}
