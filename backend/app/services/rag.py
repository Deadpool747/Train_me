from typing import Any


def retrieve_knowledge(category: str, trait_focus: str) -> list[dict[str, Any]]:
    # Placeholder RAG retrieval layer (replace with pgvector lookup in production)
    snippets = {
        "conflict": [
            {
                "framework": "Thomas-Kilmann",
                "text": "Balance assertiveness with cooperativeness to de-escalate conflict effectively.",
            }
        ],
        "leadership": [
            {
                "framework": "Transformational Leadership",
                "text": "Leaders improve outcomes by modeling values and individualized consideration.",
            }
        ],
    }
    return snippets.get(category, []) + [{"framework": "CBT", "text": f"Reframe automatic thoughts impacting {trait_focus}."}]
