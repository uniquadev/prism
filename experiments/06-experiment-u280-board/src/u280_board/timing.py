"""Measurements of one reduction from the times its frames passed a point.

Both backends reduce to the same input: one ``Frame`` per frame seen at the
card's MAC (simulation) or at the host's network card (board). Each metric is
computed here, once, from those records.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

# Preamble and start delimiter (8), FCS (4) and the minimum interframe gap (12):
# the bytes a frame occupies on the wire beyond the ones a capture records.
WIRE_OVERHEAD_BYTES = 24
CONTROL, DATA, RESULT = 1, 2, 3


@dataclass(frozen=True)
class Frame:
    time_ns: float
    to_node: bool
    length: int
    packet_class: int


def split_operations(frames: Iterable[Frame], gap_ns: float) -> list[list[Frame]]:
    """Frames separated by more than ``gap_ns`` from the previous one start a new operation."""
    operations: list[list[Frame]] = []
    last = None
    for frame in sorted(frames, key=lambda item: item.time_ns):
        if last is None or frame.time_ns - last > gap_ns:
            operations.append([])
        operations[-1].append(frame)
        last = frame.time_ns
    return operations


def result_rate_gbps(frames: Sequence[Frame]) -> float | None:
    """Wire rate of the RESULT burst: every frame after the first, over the time
    from the first to the last; 100 Gbit/s is the line rate."""
    results = [frame for frame in frames if not frame.to_node and frame.packet_class == RESULT]
    if len(results) < 2 or results[-1].time_ns <= results[0].time_ns:
        return None
    wire_bits = sum(8 * (frame.length + WIRE_OVERHEAD_BYTES) for frame in results[1:])
    return wire_bits / (results[-1].time_ns - results[0].time_ns)


def final_latency_ns(frames: Sequence[Frame]) -> float | None:
    """From the last DATA frame sent to the node to the first RESULT frame from it."""
    data = [frame.time_ns for frame in frames if frame.to_node and frame.packet_class == DATA]
    results = [
        frame.time_ns for frame in frames if not frame.to_node and frame.packet_class == RESULT
    ]
    if not data or not results:
        return None
    return results[0] - data[-1]


def control_round_trips_ns(frames: Sequence[Frame]) -> list[float]:
    """Each CONTROL frame sent to the node, to the next CONTROL frame from it."""
    trips, pending = [], None
    for frame in frames:
        if frame.packet_class != CONTROL:
            continue
        if frame.to_node:
            pending = frame.time_ns
        elif pending is not None:
            trips.append(frame.time_ns - pending)
            pending = None
    return trips


def result_frames(frames: Sequence[Frame]) -> tuple[int, int]:
    results = [frame for frame in frames if not frame.to_node and frame.packet_class == RESULT]
    return len(results), sum(frame.length for frame in results)


def summary(frames: Sequence[Frame]) -> dict[str, float | int | None]:
    count, length = result_frames(frames)
    trips = control_round_trips_ns(frames)
    return {
        "result_frames": count,
        "result_frame_bytes": length,
        "result_rate_gbps": result_rate_gbps(frames),
        "final_latency_ns": final_latency_ns(frames),
        "control_round_trip_min_ns": min(trips) if trips else None,
    }
