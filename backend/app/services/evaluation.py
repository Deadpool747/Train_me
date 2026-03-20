from typing import Any

from app.services.llm import generate_explanation_with_llm
from app.services.rag import retrieve_knowledge


async def evaluate_response(
    scenario_category: str,
    scenario_text: str,
    option_text: str,
    option_rubric: dict[str, float],
    free_text: str | None,
) -> tuple[dict[str, Any], str, bool]:
    trait_deltas = {k: float(v) for k, v in option_rubric.items()} if option_rubric else {}
    if free_text and len(free_text.strip()) > 120:
        trait_deltas["communication"] = trait_deltas.get("communication", 0.0) + 1.5

    knowledge = retrieve_knowledge(scenario_category, "decision_making")

    llm_text = await generate_explanation_with_llm(
        scenario_category=scenario_category,
        scenario_text=scenario_text,
        option_text=option_text,
        free_text=free_text,
        retrieved_knowledge=knowledge,
    )
    if llm_text:
        return trait_deltas, llm_text, True

    kb_line = knowledge[0]["text"] if knowledge else "Reflect on trade-offs and stakeholder impact."
    explanation = (
        "Your choice shows a specific behavioral pattern. "
        f"Psychological framing: {kb_line} "
        "Try adding empathy, clear intent, and collaborative language in your next response."
    )
    return trait_deltas, explanation, False
