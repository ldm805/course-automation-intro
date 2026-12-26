"""ex02 PID 的验收测试。"""

from __future__ import annotations

import pytest

from exercises.ex02_pid.pid import PID, IncrementalPID, closed_loop, overshoot_percent


def test_proportional_only() -> None:
    pid = PID(kp=2.0, setpoint=1.0)
    assert pid.update(0.0) == pytest.approx(2.0)


def test_integral_accumulates() -> None:
    pid = PID(kp=0.0, ki=1.0, sample_time=0.1, setpoint=1.0)
    out = 0.0
    for _ in range(10):
        out = pid.update(0.0)
    assert out == pytest.approx(1.0)


def test_no_derivative_kick_on_setpoint_change() -> None:
    pid = PID(kp=0.0, kd=1.0, sample_time=0.1, setpoint=0.0)
    assert pid.update(0.0) == pytest.approx(0.0)
    pid.setpoint = 1.0
    assert pid.update(0.0) == pytest.approx(0.0)


def test_derivative_acts_on_measurement() -> None:
    pid = PID(kp=0.0, kd=1.0, sample_time=0.1, setpoint=0.0)
    pid.update(0.0)
    assert pid.update(1.0) == pytest.approx(-10.0)


def test_antwindup_freezes_integral() -> None:
    pid = PID(kp=1.0, ki=10.0, sample_time=0.01, setpoint=100.0, output_limits=(0.0, 1.0))
    out = 0.0
    for _ in range(200):
        out = pid.update(0.0)
    assert out == pytest.approx(1.0)
    assert pid.integral == pytest.approx(0.0, abs=1e-12)


def test_integral_grows_when_not_saturated() -> None:
    pid = PID(kp=1.0, ki=10.0, sample_time=0.01, setpoint=0.5, output_limits=(0.0, 1.0))
    for _ in range(10):
        pid.update(0.0)
    assert pid.integral > 0.0


def test_reset_clears_state() -> None:
    pid = PID(kp=1.0, ki=1.0, setpoint=1.0)
    pid.update(0.0)
    pid.reset()
    assert pid.integral == 0.0


def test_incremental_holds_when_measurement_steady() -> None:
    pid = IncrementalPID(kp=2.0, sample_time=0.1, setpoint=1.0)
    first = pid.update(0.0)
    second = pid.update(0.0)
    assert first == pytest.approx(2.0)
    assert second == pytest.approx(2.0)


def test_incremental_output_is_limited() -> None:
    pid = IncrementalPID(kp=10.0, sample_time=0.1, setpoint=1.0, output_limits=(0.0, 1.0))
    assert pid.update(0.0) == pytest.approx(1.0)


def test_closed_loop_converges() -> None:
    pid = PID(kp=2.0, ki=1.0, kd=0.05, setpoint=1.0)
    curve = closed_loop(pid, plant_tau=0.5, duration=20.0, dt=0.01)
    assert len(curve) == 2000
    assert curve[-1] == pytest.approx(1.0, abs=0.02)
    assert overshoot_percent(curve, 1.0) < 20.0


def test_closed_loop_rejects_bad_params() -> None:
    pid = PID(kp=1.0)
    with pytest.raises(ValueError):
        closed_loop(pid, plant_tau=0.0)


def test_overshoot_percent() -> None:
    assert overshoot_percent([0.2, 0.5, 1.0], 1.0) == pytest.approx(0.0)
    assert overshoot_percent([0.2, 1.1, 1.0], 1.0) == pytest.approx(10.0)
