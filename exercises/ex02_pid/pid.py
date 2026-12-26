"""PID 控制器的两种实现：位置式与增量式，带输出限幅和抗积分饱和。

约定：所有时间单位是秒，`sample_time` 是控制周期。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass
class PID:
    """位置式 PID。

    微分作用于测量值：设定值突变不会产生微分冲击（derivative kick）。
    输出饱和且误差仍向饱和方向增长时，冻结积分项（条件积分抗饱和）。
    """

    kp: float
    ki: float = 0.0
    kd: float = 0.0
    sample_time: float = 0.01
    output_limits: tuple[float, float] | None = None
    setpoint: float = 0.0

    integral: float = field(default=0.0, init=False)
    _prev_measurement: float | None = field(default=None, init=False)

    def reset(self) -> None:
        """清空积分和微分历史，回到初始状态。"""
        self.integral = 0.0
        self._prev_measurement = None

    def _clip(self, value: float) -> float:
        if self.output_limits is None:
            return value
        low, high = self.output_limits
        return max(low, min(high, value))

    def update(self, measurement: float) -> float:
        """输入一次测量值，返回本周期控制量。"""
        error = self.setpoint - measurement

        derivative = 0.0
        if self._prev_measurement is not None:
            derivative = -(measurement - self._prev_measurement) / self.sample_time

        candidate = self.integral + self.ki * error * self.sample_time
        raw = self.kp * error + candidate + self.kd * derivative
        clipped = self._clip(raw)

        # 条件积分：饱和且误差仍在把输出往饱和方向推时，不累加积分
        saturated = clipped != raw
        if not saturated or error * (raw - clipped) <= 0:
            self.integral = candidate

        self._prev_measurement = measurement
        return clipped


@dataclass
class IncrementalPID:
    """增量式 PID，输出只累加本次增量。"""

    kp: float
    ki: float = 0.0
    kd: float = 0.0
    sample_time: float = 0.01
    output_limits: tuple[float, float] | None = None
    setpoint: float = 0.0

    output: float = field(default=0.0, init=False)
    _e1: float = field(default=0.0, init=False)
    _e2: float = field(default=0.0, init=False)

    def reset(self) -> None:
        self.output = 0.0
        self._e1 = 0.0
        self._e2 = 0.0

    def _clip(self, value: float) -> float:
        if self.output_limits is None:
            return value
        low, high = self.output_limits
        return max(low, min(high, value))

    def update(self, measurement: float) -> float:
        """输入一次测量值，返回累加后的控制量。"""
        error = self.setpoint - measurement
        delta = (
            self.kp * (error - self._e1)
            + self.ki * self.sample_time * error
            + self.kd * (error - 2 * self._e1 + self._e2) / self.sample_time
        )
        self._e2, self._e1 = self._e1, error
        self.output = self._clip(self.output + delta)
        return self.output


def closed_loop(
    controller: PID | IncrementalPID,
    plant_tau: float = 0.5,
    duration: float = 20.0,
    dt: float = 0.01,
) -> list[float]:
    """一阶惯性对象 + 控制器的闭环仿真，返回每个步长的对象输出。"""
    if plant_tau <= 0 or duration <= 0 or dt <= 0:
        raise ValueError("plant_tau、duration、dt 必须大于 0")
    y = 0.0
    out: list[float] = []
    for _ in range(int(duration / dt)):
        u = controller.update(y)
        y += dt * (u - y) / plant_tau
        out.append(y)
    return out


def overshoot_percent(curve: Iterable[float], setpoint: float) -> float:
    """返回超调量百分比，未超过设定值时返回 0。"""
    peak = max(curve)
    if setpoint <= 0:
        raise ValueError("setpoint 必须大于 0")
    return max(0.0, (peak - setpoint) / setpoint * 100.0)
