"""串口数据帧的打包与流式解析。

帧格式（共 5 + N 字节）::

    AA 55 | LEN | SEQ | CMD | DATA[LEN] | CRC_LO CRC_HI

CRC 是 CRC-16/MODBUS，计算范围从 LEN 到 DATA 末尾，小端存放。
"""

from __future__ import annotations

from dataclasses import dataclass, field

HEADER = b"\xaa\x55"
HEAD_SIZE = 3  # 帧头 2 字节 + 长度 1 字节
CRC_SIZE = 2
FRAME_OVERHEAD = 7  # 帧头 2 + 长度 1 + seq 1 + cmd 1 + CRC 2
MAX_PAYLOAD = 64

CMD_DATA = 0x01
CMD_ACK = 0x02


def crc16_modbus(data: bytes) -> int:
    """CRC-16/MODBUS：初值 0xFFFF，反向多项式 0xA001。"""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


@dataclass(frozen=True)
class Frame:
    """一帧数据。"""

    seq: int
    cmd: int
    data: bytes = b""


def build_frame(seq: int, cmd: int, data: bytes = b"") -> bytes:
    """把字段打包成字节流，参数非法时直接报错。"""
    if not 0 <= seq <= 0xFF:
        raise ValueError("seq 必须在 0~255")
    if not 0 <= cmd <= 0xFF:
        raise ValueError("cmd 必须在 0~255")
    if len(data) > MAX_PAYLOAD:
        raise ValueError(f"负载不能超过 {MAX_PAYLOAD} 字节")
    body = bytes([len(data), seq, cmd]) + data
    crc = crc16_modbus(body)
    return HEADER + body + bytes([crc & 0xFF, crc >> 8])


def encode(frame: Frame) -> bytes:
    """把 Frame 对象编码成字节流。"""
    return build_frame(frame.seq, frame.cmd, frame.data)


@dataclass
class FrameParser:
    """流式解析器：把任意切分的字节流还原成帧。

    遇到噪声字节、长度非法或 CRC 错误时逐字节重同步，不会把缓冲区卡死。
    """

    crc_errors: int = field(default=0, init=False)
    dropped_bytes: int = field(default=0, init=False)
    _buf: bytearray = field(default_factory=bytearray, init=False)

    def feed(self, chunk: bytes) -> list[Frame]:
        """送进一段字节，返回本次能解析出的完整帧。"""
        self._buf.extend(chunk)
        frames: list[Frame] = []
        while True:
            idx = self._buf.find(HEADER)
            if idx < 0:
                # 尾部单个 AA 可能是被切断的帧头，必须留着
                if len(self._buf) > 1:
                    self.dropped_bytes += len(self._buf) - 1
                    del self._buf[:-1]
                break
            if idx:
                self.dropped_bytes += idx
                del self._buf[:idx]
            if len(self._buf) < HEAD_SIZE:
                break
            length = self._buf[2]
            if length > MAX_PAYLOAD:
                # 长度非法，说明这个帧头是噪声，跳一字节重新同步
                self.dropped_bytes += 1
                del self._buf[0]
                continue
            total = FRAME_OVERHEAD + length
            if len(self._buf) < total:
                break
            body_end = FRAME_OVERHEAD - CRC_SIZE + length
            body = bytes(self._buf[2:body_end])
            crc_rx = self._buf[body_end] | (self._buf[body_end + 1] << 8)
            if crc16_modbus(body) != crc_rx:
                self.crc_errors += 1
                del self._buf[0]
                continue
            frames.append(Frame(seq=body[1], cmd=body[2], data=body[3:]))
            del self._buf[:total]
        return frames

    @property
    def pending(self) -> int:
        """缓冲区里还没消费的字节数。"""
        return len(self._buf)
