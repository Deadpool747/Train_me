# Placeholder for RL/bandit policy update jobs.
# This can be connected to Redis queue + offline replay logs.

def recommend_next_mix(current_scores: dict[str, float]) -> dict[str, float]:
    gaps = sorted(current_scores.items(), key=lambda kv: kv[1])
    focus = [k for k, _ in gaps[:2]]
    return {
        "focus_traits": focus,
        "novelty_ratio": 0.2,
        "difficulty_shift": 1 if sum(current_scores.values()) / max(len(current_scores), 1) > 60 else 0,
    }
