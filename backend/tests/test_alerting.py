from types import SimpleNamespace

from app.services.alerting import _loss_never_decreased_last_10


def test_flat_loss_last_10_triggers():
    metrics = [SimpleNamespace(loss=1.0 + i * 0.01) for i in range(10)]
    assert _loss_never_decreased_last_10(metrics) is True


def test_decreasing_loss_not_triggered():
    metrics = [SimpleNamespace(loss=2.0 - i * 0.1) for i in range(10)]
    assert _loss_never_decreased_last_10(metrics) is False


def test_short_history_not_triggered():
    metrics = [SimpleNamespace(loss=1.0)] * 5
    assert _loss_never_decreased_last_10(metrics) is False
