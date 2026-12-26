"""ex04 阶跃响应对比图的验收测试。"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from exercises.ex02_pid.pid import overshoot_percent
from exercises.ex04_step_plot.plot_step import (
    build_figure,
    control_curves,
    first_order_curves,
    main,
    second_order_plant,
    time_axis,
)


def test_time_axis_includes_both_ends() -> None:
    t = time_axis(1.0, 0.01)
    assert len(t) == 101
    assert t[0] == 0.0
    assert t[-1] == pytest.approx(1.0)


def test_time_axis_rejects_bad_params() -> None:
    with pytest.raises(ValueError):
        time_axis(0.0, 0.01)
    with pytest.raises(ValueError):
        time_axis(1.0, 0.0)


def test_first_order_curves_start_at_zero_and_converge() -> None:
    t, curves = first_order_curves(taus=(0.5, 2.0), gain=2.0, duration=10.0)
    assert set(curves) == {0.5, 2.0}
    for values in curves.values():
        assert len(values) == len(t)
        assert values[0] == pytest.approx(0.0)
        # T=2 s 跑 10 s 是 5 个时间常数，还剩 0.7% 的差值，容差给 2%
        assert values[-1] == pytest.approx(2.0, abs=0.02)
    # 时间常数越小，同一时刻响应越快
    assert curves[0.5][len(t) // 10] > curves[2.0][len(t) // 10]


def test_second_order_plant_rejects_bad_params() -> None:
    from exercises.ex02_pid.pid import PID

    with pytest.raises(ValueError):
        second_order_plant(PID(kp=1.0), wn=0.0)


def test_control_curves_show_integral_and_derivative_effects() -> None:
    t, curves = control_curves()
    assert len(t) == 15000

    p_curve = curves["P  (kp=2)"]
    pi_curve = curves["PI  (kp=2, ki=1)"]
    pid_curve = curves["PID  (kp=2, ki=1, kd=0.2)"]

    # 纯 P：稳态误差 1/(1+2)，即 2/3
    assert p_curve[-1] == pytest.approx(2.0 / 3.0, abs=0.01)
    # 加积分：稳态误差消掉
    assert pi_curve[-1] == pytest.approx(1.0, abs=0.02)
    assert pid_curve[-1] == pytest.approx(1.0, abs=0.02)
    # 加微分：超调明显下降
    pi_overshoot = overshoot_percent(pi_curve, 1.0)
    pid_overshoot = overshoot_percent(pid_curve, 1.0)
    assert pi_overshoot > 20.0
    assert pid_overshoot < pi_overshoot / 2


def test_figure_has_two_panels_with_curves() -> None:
    fig = build_figure()
    assert len(fig.axes) == 2
    left, right = fig.axes
    assert len(left.lines) == 4  # 3 条曲线 + 1 条参考线
    assert len(right.lines) == 4
    assert left.get_title() == "First-order step response"
    assert right.get_title() == "Second-order plant: P / PI / PID"
    plt.close(fig)


def test_build_figure_saves_png(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "step.png"
    fig = build_figure(save_path=target)
    assert target.exists()
    assert target.stat().st_size > 10_000
    assert target.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    plt.close(fig)


def test_main_writes_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    target = tmp_path / "cli.png"
    monkeypatch.setattr(sys, "argv", ["plot_step.py", "--save", str(target)])
    main()
    assert target.exists()
    assert "已保存" in capsys.readouterr().out
