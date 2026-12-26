"""ex04：阶跃响应对比图。

左图：一阶惯性环节取不同时间常数 T 的解析阶跃响应。
右图：二阶欠阻尼对象在 P / PI / PID 三种控制下的闭环阶跃响应。

用法::

    python exercises/ex04_step_plot/plot_step.py --save outputs/step_response.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无显示器环境（CI、服务器）也能出图

# 允许 `python exercises/ex04_step_plot/plot_step.py` 直接运行：
# 把仓库根目录补进 sys.path，和 pytest 的 pythonpath 保持一致
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from exercises.ex01_signal_basics.signal import FirstOrderLag  # noqa: E402
from exercises.ex02_pid.pid import PID  # noqa: E402

DEFAULT_TAUS = (0.5, 1.0, 2.0)


def time_axis(duration: float, dt: float) -> list[float]:
    """从 0 到 duration 的时间轴，含两端。"""
    if duration <= 0 or dt <= 0:
        raise ValueError("duration 和 dt 必须大于 0")
    return [i * dt for i in range(int(duration / dt) + 1)]


def first_order_curves(
    taus: tuple[float, ...] = DEFAULT_TAUS,
    gain: float = 1.0,
    duration: float = 10.0,
    dt: float = 0.01,
) -> tuple[list[float], dict[float, list[float]]]:
    """解析解算出不同时间常数下的阶跃响应。"""
    t = time_axis(duration, dt)
    curves: dict[float, list[float]] = {}
    for tau in taus:
        lag = FirstOrderLag(gain=gain, tau=tau)
        curves[tau] = [lag.step_response(x) for x in t]
    return t, curves


def second_order_plant(
    controller: PID,
    wn: float = 2.0,
    zeta: float = 0.2,
    duration: float = 15.0,
    dt: float = 0.001,
) -> list[float]:
    """二阶欠阻尼对象 y'' + 2*zeta*wn*y' + wn^2*y = wn^2*u 的前向欧拉仿真。

    zeta 取 0.2，故意做成欠阻尼，这样纯 P 控制就会出现明显振荡和超调。
    """
    if wn <= 0 or dt <= 0 or duration <= 0:
        raise ValueError("wn、dt、duration 必须大于 0")
    y = 0.0
    v = 0.0
    out: list[float] = []
    for _ in range(int(duration / dt)):
        u = controller.update(y)
        acc = wn * wn * (u - y) - 2.0 * zeta * wn * v
        v += dt * acc
        y += dt * v
        out.append(y)
    return out


def control_curves(
    setpoint: float = 1.0,
    duration: float = 15.0,
    dt: float = 0.001,
) -> tuple[list[float], dict[str, list[float]]]:
    """同一二阶对象在 P / PI / PID 下的闭环阶跃响应。

    控制器的 sample_time 必须和仿真步长 dt 一致：两者不一致时积分增益会被
    等效放大（0.01 对 0.001 就是 10 倍），闭环会直接发散。
    """
    specs = {
        "P  (kp=2)": PID(kp=2.0, sample_time=dt, setpoint=setpoint),
        "PI  (kp=2, ki=1)": PID(kp=2.0, ki=1.0, sample_time=dt, setpoint=setpoint),
        "PID  (kp=2, ki=1, kd=0.2)": PID(
            kp=2.0, ki=1.0, kd=0.2, sample_time=dt, setpoint=setpoint
        ),
    }
    curves: dict[str, list[float]] = {}
    for label, controller in specs.items():
        curves[label] = second_order_plant(controller, duration=duration, dt=dt)
    return time_axis(duration, dt)[1:], curves


def build_figure(save_path: Path | None = None) -> Figure:
    """画图；给了 save_path 就顺手存盘，返回 Figure 方便测试。"""
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(11.0, 4.2), constrained_layout=True)

    t_lag, lag_curves = first_order_curves()
    for tau, values in lag_curves.items():
        ax_left.plot(t_lag, values, label=f"T = {tau:g} s")
    ax_left.axhline(1.0, color="0.6", linestyle="--", linewidth=1)
    ax_left.set_title("First-order step response")
    ax_left.set_xlabel("time (s)")
    ax_left.set_ylabel("output")
    ax_left.grid(alpha=0.3)
    ax_left.legend()

    t_ctrl, ctrl_result = control_curves()
    for label, values in ctrl_result.items():
        ax_right.plot(t_ctrl, values, label=label)
    ax_right.axhline(1.0, color="0.6", linestyle="--", linewidth=1)
    ax_right.set_title("Second-order plant: P / PI / PID")
    ax_right.set_xlabel("time (s)")
    ax_right.set_ylabel("output")
    ax_right.set_ylim(0.0, 1.6)
    ax_right.grid(alpha=0.3)
    ax_right.legend(loc="lower right")

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    return fig


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="画阶跃响应对比图")
    parser.add_argument(
        "--save",
        type=Path,
        default=Path("outputs/step_response.png"),
        help="图片保存路径，默认 outputs/step_response.png",
    )
    args = parser.parse_args(argv)

    fig = build_figure(save_path=args.save)
    print(f"已保存：{args.save}")
    plt.close(fig)


if __name__ == "__main__":
    main()
