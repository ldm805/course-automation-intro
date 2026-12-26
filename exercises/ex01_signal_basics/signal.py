"""一阶惯性环节与滑动平均滤波的最小实现（练习参考解）。

只依赖标准库，实验机上不用装任何东西就能跑。
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class FirstOrderLag:
    """一阶惯性环节 G(s) = K / (T*s + 1)。"""

    gain: float = 1.0
    tau: float = 1.0

    def __post_init__(self) -> None:
        if self.tau <= 0:
            raise ValueError("时间常数 tau 必须大于 0")
        if self.gain < 0:
            raise ValueError("增益 gain 不能为负")

    def step_response(self, t: float) -> float:
        """单位阶跃输入下，t 时刻的解析输出。"""
        if t < 0:
            raise ValueError("时间 t 不能为负")
        return self.gain * (1.0 - math.exp(-t / self.tau))

    def simulate(self, duration: float, dt: float, amplitude: float = 1.0) -> list[float]:
        """前向欧拉法离散仿真，返回从 0 到 duration 的每个步长输出。"""
        if duration <= 0 or dt <= 0:
            raise ValueError("duration 和 dt 必须大于 0")
        steps = int(duration / dt)
        y = 0.0
        out = [y]
        for _ in range(steps):
            y += dt * (self.gain * amplitude - y) / self.tau
            out.append(y)
        return out


def moving_average(values: Iterable[float], window: int) -> list[float]:
    """滑动平均，返回长度为 len(values) - window + 1 的序列。"""
    data = list(values)
    if window < 1:
        raise ValueError("窗口长度 window 必须大于等于 1")
    if window > len(data):
        return []
    total = sum(data[:window])
    out = [total / window]
    for i in range(window, len(data)):
        total += data[i] - data[i - window]
        out.append(total / window)
    return out
