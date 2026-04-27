"""Health score badge tiers for UI and tests."""


def score_badge_tier(score: int | None) -> str:
    if score is None:
        return "unknown"
    if score > 80:
        return "good"
    if score >= 60:
        return "warn"
    return "bad"
