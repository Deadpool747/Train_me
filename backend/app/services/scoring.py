from dataclasses import dataclass


@dataclass
class ScoreUpdate:
    new_value: float
    new_uncertainty: float


def bayesian_like_update(prior: float, uncertainty: float, observed: float, alpha: float = 0.25) -> ScoreUpdate:
    gain = alpha * (uncertainty / (uncertainty + 10.0))
    posterior = prior + gain * (observed - prior)
    posterior = max(0.0, min(100.0, posterior))
    new_uncertainty = max(5.0, uncertainty * 0.95)
    return ScoreUpdate(new_value=posterior, new_uncertainty=new_uncertainty)


def with_recency(prior: float, session_score: float, recent_weight: float = 0.35) -> float:
    return max(0.0, min(100.0, (recent_weight * session_score) + ((1 - recent_weight) * prior)))
