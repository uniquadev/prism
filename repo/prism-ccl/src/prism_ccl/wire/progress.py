"""Hop-local ACK, gap and byte/interval credit frames."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from enum import IntEnum

from ..domain.ethernet import MacAddress
from ..domain.model import OperationKey
from .data import (
    CLASS_HEADER_OFFSET,
    CONTROL_WORD_BYTES,
    MIN_ETHERNET_FRAME_BYTES,
    PacketClass,
    build_frame,
    is_frame_of,
)
from .masks import ProgressFlags

PROGRESS_HEADER_BYTES = 44
# The selective-gap intervals follow the header.
PROGRESS_HOLES_OFFSET = CLASS_HEADER_OFFSET + PROGRESS_HEADER_BYTES
_PROGRESS = struct.Struct("!QHHHI HHH II HI BB HH")
_HOLE = struct.Struct("!II")
assert _PROGRESS.size == PROGRESS_HEADER_BYTES


class ProgressStatus(IntEnum):
    ACCEPTED = 0
    DUPLICATE = 1
    RETRY = 2
    OUT_OF_WINDOW = 3
    REJECTED = 4


@dataclass(frozen=True, slots=True, kw_only=True)
class ProgressPacket:
    """Hop-local acknowledgement of one DATA stream, with credits and gaps."""

    operation: OperationKey
    source_endpoint: int
    destination_endpoint: int
    stream_id: int
    packet_id: int
    cumulative_element: int
    credit_intervals: int
    credit_bytes: int
    status: ProgressStatus
    complete: bool = False
    holes: tuple[tuple[int, int], ...] = ()

    def __post_init__(self) -> None:
        for name, bits in (
            ("source_endpoint", 16),
            ("destination_endpoint", 16),
            ("stream_id", 16),
            ("packet_id", 32),
            ("cumulative_element", 32),
            ("credit_intervals", 16),
            ("credit_bytes", 32),
        ):
            if not 0 <= getattr(self, name) < 1 << bits:
                raise ValueError(f"{name} exceeds {bits} bits")
        if len(self.holes) > 32 or any(
            not 0 <= first < last < 1 << 32 for first, last in self.holes
        ):
            raise ValueError("invalid selective gap intervals")
        if tuple(sorted(self.holes)) != self.holes:
            raise ValueError("gap intervals must be sorted")


def encode_progress_frame(
    packet: ProgressPacket, *, destination_mac: MacAddress, source_mac: MacAddress, mtu: int
) -> bytes:
    body = b"".join(_HOLE.pack(first, last) for first, last in packet.holes)
    if not 576 <= mtu <= 9216 or CONTROL_WORD_BYTES + PROGRESS_HEADER_BYTES + len(body) > mtu:
        raise ValueError("PROGRESS exceeds negotiated MTU")
    header = _PROGRESS.pack(
        packet.operation.job_id,
        packet.operation.group_id,
        packet.operation.group_generation,
        packet.operation.operation_id,
        packet.operation.operation_generation,
        packet.source_endpoint,
        packet.destination_endpoint,
        packet.stream_id,
        packet.packet_id,
        packet.cumulative_element,
        packet.credit_intervals,
        packet.credit_bytes,
        int(packet.status),
        ProgressFlags.COMPLETE if packet.complete else ProgressFlags(0),
        len(packet.holes),
        0,
    )
    return build_frame(
        PacketClass.PROGRESS,
        header + body,
        destination_mac=destination_mac,
        source_mac=source_mac,
    )


def decode_progress_frame(frame: bytes, *, mtu: int) -> ProgressPacket:
    if len(frame) < max(MIN_ETHERNET_FRAME_BYTES, PROGRESS_HOLES_OFFSET):
        raise ValueError("truncated PROGRESS frame")
    if not is_frame_of(frame, PacketClass.PROGRESS):
        raise ValueError("invalid PROGRESS frame type or version")
    (
        job_id,
        group_id,
        group_generation,
        operation_id,
        operation_generation,
        source_endpoint,
        destination_endpoint,
        stream_id,
        packet_id,
        cumulative_element,
        credit_intervals,
        credit_bytes,
        status,
        flags,
        hole_count,
        reserved,
    ) = _PROGRESS.unpack_from(frame, CLASS_HEADER_OFFSET)
    end = PROGRESS_HOLES_OFFSET + hole_count * _HOLE.size
    try:
        flags = ProgressFlags(flags)
    except ValueError as error:
        raise ValueError("invalid PROGRESS flags") from error
    if (
        reserved
        or hole_count > 32
        or CONTROL_WORD_BYTES + PROGRESS_HEADER_BYTES + hole_count * _HOLE.size > mtu
        or len(frame) < end
    ):
        raise ValueError("invalid PROGRESS length or reserved field")
    if len(frame) > max(MIN_ETHERNET_FRAME_BYTES, end) or any(frame[end:]):
        raise ValueError("invalid Ethernet padding")
    holes = tuple(
        _HOLE.unpack_from(frame, PROGRESS_HOLES_OFFSET + index * _HOLE.size)
        for index in range(hole_count)
    )
    return ProgressPacket(
        operation=OperationKey(
            job_id=job_id,
            group_id=group_id,
            group_generation=group_generation,
            operation_id=operation_id,
            operation_generation=operation_generation,
        ),
        source_endpoint=source_endpoint,
        destination_endpoint=destination_endpoint,
        stream_id=stream_id,
        packet_id=packet_id,
        cumulative_element=cumulative_element,
        credit_intervals=credit_intervals,
        credit_bytes=credit_bytes,
        status=ProgressStatus(status),
        complete=ProgressFlags.COMPLETE in flags,
        holes=holes,
    )
