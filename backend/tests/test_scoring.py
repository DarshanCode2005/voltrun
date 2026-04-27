from app.scoring import score_badge_tier


def test_score_badge_tiers():
    assert score_badge_tier(None) == "unknown"
    assert score_badge_tier(81) == "good"
    assert score_badge_tier(80) == "warn"
    assert score_badge_tier(60) == "warn"
    assert score_badge_tier(59) == "bad"
