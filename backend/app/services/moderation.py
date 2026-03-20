from typing import Any


def moderation_flags(text: str | None) -> dict[str, Any]:
    if not text:
        return {"flagged": False, "reasons": []}

    banned = ["kill", "hate", "suicide", "violence"]
    hits = [word for word in banned if word in text.lower()]
    return {"flagged": len(hits) > 0, "reasons": hits}


def bias_audit_payload(user_profile: dict, trait_deltas: dict[str, float]) -> dict[str, Any]:
    return {
        "country": user_profile.get("country_code"),
        "profession": user_profile.get("profession"),
        "trait_deltas": trait_deltas,
    }
