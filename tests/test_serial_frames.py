"""ex03 串口帧与可靠传输的验收测试。"""

from __future__ import annotations

import pytest

from exercises.ex03_serial_frames.frames import (
    CMD_ACK,
    CMD_DATA,
    MAX_PAYLOAD,
    Frame,
    FrameParser,
    build_frame,
    crc16_modbus,
    encode,
)
from exercises.ex03_serial_frames.link import ReliableReceiver, ReliableSender


def test_crc16_check_value() -> None:
    # CRC-16/MODBUS 的标准校验值
    assert crc16_modbus(b"123456789") == 0x4B37
    assert crc16_modbus(b"") == 0xFFFF


def test_roundtrip() -> None:
    raw = build_frame(7, CMD_DATA, b"hello")
    parser = FrameParser()
    assert parser.feed(raw) == [Frame(7, CMD_DATA, b"hello")]
    assert parser.pending == 0


def test_decode_byte_by_byte() -> None:
    raw = build_frame(3, CMD_DATA, b"abcd")
    parser = FrameParser()
    frames: list[Frame] = []
    for byte in raw:
        frames.extend(parser.feed(bytes([byte])))
    assert frames == [Frame(3, CMD_DATA, b"abcd")]


def test_two_frames_in_one_chunk() -> None:
    parser = FrameParser()
    raw = build_frame(1, CMD_DATA, b"a") + build_frame(2, CMD_DATA, b"b")
    assert parser.feed(raw) == [Frame(1, CMD_DATA, b"a"), Frame(2, CMD_DATA, b"b")]


def test_noise_before_frame_is_dropped() -> None:
    parser = FrameParser()
    frames = parser.feed(b"\x01\x02\x03" + build_frame(9, CMD_DATA, b"x"))
    assert frames == [Frame(9, CMD_DATA, b"x")]
    assert parser.dropped_bytes == 3


def test_crc_error_counts_and_resyncs() -> None:
    raw = bytearray(build_frame(4, CMD_DATA, b"data"))
    raw[-1] ^= 0xFF
    parser = FrameParser()
    assert parser.feed(bytes(raw)) == []
    assert parser.crc_errors == 1

    frames = parser.feed(bytes(raw) + build_frame(5, CMD_DATA, b"next"))
    assert frames == [Frame(5, CMD_DATA, b"next")]
    assert parser.crc_errors == 2


def test_oversize_length_resyncs() -> None:
    parser = FrameParser()
    frames = parser.feed(b"\xaa\x55\xff" + build_frame(1, CMD_DATA, b"ok"))
    assert frames == [Frame(1, CMD_DATA, b"ok")]
    assert parser.pending == 0


@pytest.mark.parametrize(
    "seq,cmd,data",
    [
        (-1, CMD_DATA, b""),
        (256, CMD_DATA, b""),
        (0, 300, b""),
        (0, CMD_DATA, b"x" * (MAX_PAYLOAD + 1)),
    ],
)
def test_build_frame_rejects_bad_input(seq: int, cmd: int, data: bytes) -> None:
    with pytest.raises(ValueError):
        build_frame(seq, cmd, data)


def test_encode_matches_build_frame() -> None:
    assert encode(Frame(2, CMD_DATA, b"z")) == build_frame(2, CMD_DATA, b"z")


def test_receiver_delivers_once() -> None:
    receiver = ReliableReceiver()
    frame = Frame(1, CMD_DATA, b"payload")
    assert receiver.receive(frame) == Frame(1, CMD_ACK)
    assert receiver.delivered == [b"payload"]
    assert receiver.receive(frame) == Frame(1, CMD_ACK)
    assert receiver.delivered == [b"payload"]
    assert receiver.duplicates == 1


def test_receiver_ignores_ack_frames() -> None:
    receiver = ReliableReceiver()
    assert receiver.receive(Frame(1, CMD_ACK)) is None
    assert receiver.delivered == []


def test_sender_handshake() -> None:
    sender = ReliableSender(timeout=0.1)
    sender.queue(b"one")
    assert sender.poll(0.0) == Frame(0, CMD_DATA, b"one")
    assert sender.idle is False
    assert sender.on_ack(Frame(0, CMD_ACK)) is True
    assert sender.idle is True
    assert sender.seq == 1


def test_sender_rejects_wrong_ack() -> None:
    sender = ReliableSender(timeout=0.1)
    sender.queue(b"one")
    sender.poll(0.0)
    assert sender.on_ack(Frame(9, CMD_ACK)) is False
    assert sender.on_ack(Frame(0, CMD_DATA)) is False


def test_sender_retransmits_after_timeout() -> None:
    sender = ReliableSender(timeout=0.1, max_retries=3)
    sender.queue(b"x")
    assert sender.poll(0.0) == Frame(0, CMD_DATA, b"x")
    assert sender.poll(0.05) is None
    assert sender.poll(0.05) == Frame(0, CMD_DATA, b"x")
    assert sender.retransmissions == 1


def test_sender_gives_up_after_max_retries() -> None:
    sender = ReliableSender(timeout=0.1, max_retries=2)
    sender.queue(b"lost")
    sender.poll(0.0)
    for _ in range(3):
        sender.poll(0.1)
    assert sender.failed == [0]
    assert sender.retransmissions == 2
    assert sender.idle is True
    assert sender.poll(0.1) is None


def test_end_to_end_with_loss() -> None:
    sender = ReliableSender(timeout=0.1, max_retries=10)
    receiver = ReliableReceiver()
    parser = FrameParser()
    payloads = [bytes([i]) for i in range(5)]
    for payload in payloads:
        sender.queue(payload)

    sent = 0
    for _ in range(2000):
        frame = sender.poll(0.05)
        if frame is None:
            if sender.idle:
                break
            continue
        sent += 1
        if sent % 3 == 0:  # 每三帧丢一帧
            continue
        for received in parser.feed(encode(frame)):
            ack = receiver.receive(received)
            if ack is not None:
                sender.on_ack(ack)

    assert receiver.delivered == payloads
    assert sender.retransmissions >= 1
    assert sender.failed == []
