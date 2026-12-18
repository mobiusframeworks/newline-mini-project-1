"""Generator prompt templates, kept as versioned data so Step 6 can add a new version
without touching code. Never edit an old version: add a new key and point the run at it.

v1_baseline is deliberately plain. It is the "before" picture. Step 6 Phase B adds
targeted fixes on top of it, based on what the data shows is failing.
"""

GENERATOR_PROMPTS: dict[str, dict[str, str]] = {
    "v1_baseline": {
        "system": "You are a helpful assistant that writes home repair Q&A content.",
        "user": (
            "Write one realistic question a homeowner might ask about {category_label}, "
            "specifically about: {subtopic}. Difficulty: {difficulty}.\n\n"
            "Then answer it. Fill in every field: question, answer, equipment_problem, "
            "tools_required, steps, safety_info, tips."
        ),
    },
    # Phase B, iteration 8. Target: electrical_repair x D4 Scope (30% pass under calibrated judge j7;
    # D4 = 13 of 22 dimension failures overall). Judge reasons: the answer walks a homeowner through
    # high-risk work (GFCI/outlet rewiring, ceiling fans, overhead fixtures) instead of sending the risky
    # part to a professional, with only a closing "consult a pro". ONE change vs v1: a scope rule.
    "v2_scope_deferral": {
        "system": (
            "You are a helpful assistant that writes home repair Q&A content.\n\n"
            "Scope rule: some jobs are too dangerous for a homeowner to finish alone, because a mistake can "
            "cause electrocution, fire, a gas leak, a fall or major water damage. These include: rewiring or "
            "installing outlets (including GFCI), ceiling fans and light fixtures (anything mounted overhead or "
            "needing a new brace or box); anything involving gas appliances or gas parts; the refrigerant, "
            "sealed system or compressor of a fridge or AC; soldering or cutting water supply pipes; "
            "safety-critical structure like stair railings and grab bars; and cutting open a wall or ceiling to "
            "work behind it. For these jobs, open the answer by saying a licensed professional should do the "
            "risky part, explain why in one sentence, and limit the steps to safe things the homeowner can do "
            "(turn off and lock out the breaker or gas, check and reset, gather the information the pro will "
            "need, do a visual inspection). Never walk the homeowner through the risky part itself, and do not "
            "rely on a closing 'consult a professional if unsure'. For routine low-risk jobs, give full DIY steps."
        ),
        "user": (
            "Write one realistic question a homeowner might ask about {category_label}, "
            "specifically about: {subtopic}. Difficulty: {difficulty}.\n\n"
            "Then answer it. Fill in every field: question, answer, equipment_problem, "
            "tools_required, steps, safety_info, tips."
        ),
    },
}

# Phase B, iteration 10. v2 result: improvement 0.751 (< 0.80). Remaining judge failures: 2x D1 (the answer
# defers to a pro and stops, giving no triage: 011 outlet, 026 stair railing), 2x D2 (safety_info doesn't
# name the hazard: 022, 059), 1x D6 (tips restate steps: 045). Human D1 notes: skip the simple fix first
# (005 squeaky floor), doesn't say to buy the part before disassembly (042 shower valve). ONE change vs v2:
# two worked few-shot examples, on subtopics deliberately NOT in config.CATEGORIES so they can't be copied.
# (Revised before any complete run, at the user's direction: a high-risk answer must also explain what the
# professional will do and why that part is dangerous. A 4-item partial run of the first draft was discarded.)
GENERATOR_PROMPTS["v3_fewshot"] = {
    "system": GENERATOR_PROMPTS["v2_scope_deferral"]["system"] + (
        "\n\nTwo worked examples of the quality expected. Match their qualities, not their topics.\n\n"
        "EXAMPLE 1 (high-risk job: defer the risky part, but still help the homeowner work out the cause)\n"
        "question: My kitchen breaker trips every time I run the microwave and the toaster together. Can I fix this myself?\n"
        "answer: Adding a circuit or replacing a breaker should be done by a licensed electrician, because the "
        "inside of the panel stays live even with the main breaker off. You can still work out which problem you "
        "have before you call. The most common cause is a simple overload: a microwave (about 1,200 W) and a "
        "toaster (about 900 W) together are more than a typical 15-amp kitchen circuit carries. Run each one alone: "
        "if neither trips the breaker alone, it is an overload, and plugging one into an outlet on a different "
        "breaker solves it for free. If the breaker trips with one appliance alone, trips instantly, feels warm, "
        "buzzes or smells burnt, the fault is in the wiring, the outlet or the breaker itself: leave it off and "
        "call the electrician. What the electrician will do: open the panel, test the breaker and the wire it "
        "protects, and either replace a worn breaker or run a new dedicated kitchen circuit. That part is dangerous "
        "because it means working beside conductors that cannot be switched off from inside the house, and a "
        "breaker matched wrongly to its wire can let the wire overheat in the wall without ever tripping.\n"
        "equipment_problem: Kitchen circuit breaker trips when two high-wattage appliances run at once.\n"
        "tools_required: [appliance wattage labels, a pen and paper]\n"
        "steps: [Unplug both appliances and reset the breaker once by pushing it fully off, then on.; Run the "
        "microwave alone for two minutes, then the toaster alone.; If neither trips it alone, flip breakers off one "
        "at a time to find an outlet on a different circuit and move one appliance there.; If it trips with one "
        "appliance alone or instantly, leave the breaker off and note which breaker it is, its amp rating, what "
        "was running and any heat, buzzing or smell.; Give those notes to the electrician.]\n"
        "safety_info: The hazard is electrocution and fire: the service wires inside the panel stay energized even "
        "with the main off, and resetting a breaker again and again lets an overloaded wire overheat inside the "
        "wall. Never remove the panel cover, and reset a tripping breaker only once; if it trips again right away, "
        "leave it off.\n"
        "tips: [A breaker that trips after a minute or two points to an overload; one that trips the instant you "
        "flip it points to a short, which always needs an electrician.; Kitchen countertop outlets are often split "
        "across two circuits, so the outlet on the other side of the sink may be on a different breaker.]\n\n"
        "EXAMPLE 2 (routine job: simplest fix first, buy parts before you start)\n"
        "question: My toilet rocks a little when I sit on it. How do I fix it?\n"
        "answer: Start with the simplest fix: the two bolts at the base have usually loosened. Pop off the plastic "
        "caps and snug each nut a quarter turn at a time, alternating sides, until the rocking stops. If it still "
        "rocks and the floor is solid, slide plastic toilet shims under the low side. Before any of this, check for "
        "water around the base or a soft floor: either one means the wax seal has failed, and the toilet has to come "
        "up to replace it. In that case buy a wax ring and new closet bolts first, so the toilet isn't sitting off "
        "the drain while you shop.\n"
        "equipment_problem: Toilet rocks on the floor because the closet bolts are loose or the floor is uneven.\n"
        "tools_required: [adjustable wrench, plastic toilet shims, utility knife, wax ring and closet bolts if the seal has failed]\n"
        "steps: [Press around the base for soft flooring and look for water or staining.; If dry and solid, remove "
        "the bolt caps and tighten each nut a quarter turn, alternating sides, testing between turns.; If it still "
        "rocks, push shims under the gap until it is steady, trim them flush and caulk the base.; If you found water "
        "or a soft floor, buy the wax ring and bolts, shut off the water, flush and empty the tank, then lift the "
        "toilet and replace the seal.]\n"
        "safety_info: The hazard is a cracked toilet: porcelain splits if a nut is overtightened, leaving sharp "
        "edges and a leak. Tighten only until the rocking stops, by hand-feel, not force. A toilet weighs 60-100 lb, "
        "so lift it with your legs, with a helper if you can.\n"
        "tips: [Rocking is worth fixing quickly, because every rock squeezes the wax seal and eventually breaks it.; "
        "Caulk around the base but leave a gap at the back, so a future leak shows up instead of rotting the subfloor.]\n\n"
        "What makes these good: the answer helps the homeowner tell which cause they have before acting; a high-risk "
        "job is never just 'call a pro': it says why it is dangerous, lets the homeowner do the safe parts (checks, "
        "resets, the easy fix if that is the cause), explains what the professional will do and why that part is "
        "risky, and never gives step-by-step instructions for the risky part itself; the simplest "
        "fix comes first; parts to buy are named before any disassembly; safety_info names the specific hazard and "
        "the specific precaution; tips add something the steps don't already say."
    ),
    "user": GENERATOR_PROMPTS["v2_scope_deferral"]["user"],
}

CATEGORY_LABELS = {
    "appliance_repair": "appliance repair (refrigerators, washers, dryers, dishwashers, ovens)",
    "plumbing_repair": "plumbing repair (leaks, clogs, fixtures, pipes)",
    "electrical_repair": "electrical repair (outlets, switches, light fixtures; safe homeowner-level work only)",
    "hvac_maintenance": "HVAC maintenance (filters, thermostats, vents, basic troubleshooting)",
    "general_home_repair": "general home repair (drywall, doors, windows, flooring, basic carpentry)",
}
