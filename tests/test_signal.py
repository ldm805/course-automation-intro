"""ex01 的验收测试。"""

from __future__ import annotations

import math

import pytest

from exercises.ex01_signal_basics.signal import FirstOrderLag, moving_average


def test_step_response_at_zero_and_steady_state() -> None:
    lag = FirstOrderLag(gain=2.0, tau=0.5)
    assert lag.step_response(0.0) == pytest.approx(0.0)
    assert lag.step_response(0.5) == pytest.approx(2 * (1 - math.exp(-1)))
    assert lag.step_response(100.0) == pytest.approx(2.0, abs=1e-6)


def test_simulate_converges_to_gain() -> None:
    lag = FirstOrderLag(gain=2.0, tau=0.5)
    curve = lag.simulate(duration=10, dt=0.01)
    assert len(curve) == 1001
    assert curve[-1] == pytest.approx(2.0, rel=1e-2)


def test_moving_average_basic() -> None:
    assert moving_average([1, 2, 3, 4], 2) == pytest.approx([1.5, 2.5, 3.5])
    assert moving_average([5.0], 1) == pytest.approx([5.0])
    assert moving_average([1, 2], 3) == []


@pytest.mark.parametrize("gain,tau", [(1.0, 0.0), (-1.0, 1.0)])
def test_invalid_params_raise(gain: float, tau: float) -> None:
    with pytest.raises(ValueError):
        FirstOrderLag(gain=gain, tau=tau)


def test_moving_average_invalid_window() -> None:
    with pytest.raises(ValueError):
        moving_average([1, 2, 3], 0)
