"""带超时重传与去重的可靠传输，架在帧解析之上。

只保证一件事：数据帧按顺序到达且不重复。ACK 丢了就重传，接收端按 seq 去重。
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from exercises.ex03_serial_frames.frames import CMD_ACK, CMD_DATA, Frame


@dataclass
class ReliableReceiver:
    """接收端：同一 seq 只交付一次，但每次都回 ACK。"""

    delivered: list[bytes] = field(default_factory=list)
    duplicates: int = field(default=0)
    _last_seq: int | None = field(default=None, init=False)

    def receive(self, frame: Frame) -> Frame | None:
        """处理一帧，返回应该回发的 ACK（非数据帧返回 None）。"""
        if frame.cmd != CMD_DATA:
            return None
        ack = Frame(seq=frame.seq, cmd=CMD_ACK)
        if frame.seq == self._last_seq:
            self.duplicates += 1
            return ack
        self._last_seq = frame.seq
        self.delivered.append(frame.data)
        return ack


@dataclass
class ReliableSender:
    """发送端：一条消息发完再发下一条，超时无 ACK 就重传。"""

    timeout: float = 0.2
    max_retries: int = 3

    retransmissions: int = field(default=0, init=False)
    failed: list[int] = field(default_factory=list, init=False)
    seq: int = field(default=0, init=False)

    _queue: deque[bytes] = field(default_factory=deque, init=False)
    _current: bytes | None = field(default=None, init=False)
    _waited: float = field(default=0.0, init=False)
    _retries: int = field(default=0, init=False)

    def queue(self, data: bytes) -> None:
        self._queue.append(data)

    @property
    def idle(self) -> bool:
        return self._current is None and not self._queue

    def poll(self, dt: float) -> Frame | None:
        """推进 dt 秒，返回本周期要发的帧（首发或重传），没东西发返回 None。"""
        if self._current is None:
            if not self._queue:
                return None
            self._current = self._queue.popleft()
            self._waited = 0.0
            self._retries = 0
            return Frame(self.seq, CMD_DATA, self._current)

        self._waited += dt
        if self._waited < self.timeout:
            return None
        if self._retries >= self.max_retries:
            self.failed.append(self.seq)
            self._current = None
            self._waited = 0.0
            self.seq = (self.seq + 1) & 0xFF
            return None
        self._retries += 1
        self._waited = 0.0
        self.retransmissions += 1
        return Frame(self.seq, CMD_DATA, self._current)

    def on_ack(self, frame: Frame) -> bool:
        """收到 ACK：seq 对得上才算确认成功。"""
        if frame.cmd != CMD_ACK or self._current is None or frame.seq != self.seq:
            return False
        self._current = None
        self._waited = 0.0
        self._retries = 0
        self.seq = (self.seq + 1) & 0xFF
        return True
