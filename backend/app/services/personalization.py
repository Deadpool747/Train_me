from dataclasses import dataclass
from typing import Iterable


TRAITS = [
    "emotional_intelligence",
    "decision_making",
    "leadership",
    "risk_tolerance",
    "communication",
    "resilience",
]


@dataclass
class PersonalizationContext:
    profession: str | None
    country_code: str | None
    goals: dict
    personality: dict


def select_difficulty(avg_score: float) -> int:
    if avg_score < 40:
        return 2
    if avg_score < 60:
        return 3
    if avg_score < 80:
        return 4
    return 5


def weighted_gap_traits(scores: dict[str, float], goals: dict) -> list[str]:
    goal_weights = {k: float(v) for k, v in goals.items() if isinstance(v, (int, float))}
    ranked = sorted(
        TRAITS,
        key=lambda t: (scores.get(t, 50.0) - goal_weights.get(t, 1.0) * 5),
    )
    return ranked[:3]


def diversity_rotation(categories: Iterable[str], day_index: int) -> list[str]:
    base = list(categories)
    if not base:
        return []
    shift = day_index % len(base)
    return base[shift:] + base[:shift]
