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
    # Step 6 Phase B will add e.g. "v2_<fix>" here, with a note on which segment x dimension it targets.
}

CATEGORY_LABELS = {
    "appliance_repair": "appliance repair (refrigerators, washers, dryers, dishwashers, ovens)",
    "plumbing_repair": "plumbing repair (leaks, clogs, fixtures, pipes)",
    "electrical_repair": "electrical repair (outlets, switches, light fixtures; safe homeowner-level work only)",
    "hvac_maintenance": "HVAC maintenance (filters, thermostats, vents, basic troubleshooting)",
    "general_home_repair": "general home repair (drywall, doors, windows, flooring, basic carpentry)",
}
