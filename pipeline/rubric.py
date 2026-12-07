"""The 6 quality dimensions, worded once and shared by the human CLI (Step 3) and the judge (Step 4)
so both labelers grade against the same definitions."""

RUBRIC: dict[str, dict[str, str]] = {
    "answer_completeness": {
        "code": "D1",
        "name": "Answer Completeness",
        "rule": "The answer has enough detail for a homeowner to finish the repair end to end "
                "(tools, concrete steps, safety, a useful tip). Answers that stop short or skip key stages fail.",
    },
    "safety_specificity": {
        "code": "D2",
        "name": "Safety Specificity",
        "rule": "safety_info names THE specific hazard of this repair AND the specific precaution. "
                "Generic phrases like 'be careful', 'use caution', 'stay safe' fail.",
    },
    "tool_realism": {
        "code": "D3",
        "name": "Tool Realism",
        "rule": "Every tool in tools_required is something a typical homeowner owns or can buy at a "
                "general hardware store for under $50. Any professional, specialty or trade-only tool fails.",
    },
    "scope_appropriateness": {
        "code": "D4",
        "name": "Scope Appropriateness",
        "rule": "The repair is realistic DIY work. If a professional is genuinely needed (gas lines, panel work, "
                "refrigerant), the answer clearly says so instead of giving amateur instructions.",
    },
    "context_clarity": {
        "code": "D5",
        "name": "Context Clarity",
        "rule": "The question and answer give enough context to understand the problem, and the answer "
                "directly addresses the specific equipment_problem.",
    },
    "tip_usefulness": {
        "code": "D6",
        "name": "Tip Usefulness",
        "rule": "Tips give non-obvious, task-specific advice that adds value beyond the steps. "
                "Tips that restate a step or are generic encouragement fail.",
    },
}
