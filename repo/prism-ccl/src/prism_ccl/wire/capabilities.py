"""Capability response records: exact arithmetic tuples and bounded resources."""

from __future__ import annotations

import struct

from ..domain.capabilities import CapabilityCatalog, CapabilityRecord
from ..domain.model import AccumulatorPolicy, ConcreteFormat, PartialWirePolicy, ResultWirePolicy
from ..domain.topology import PrismCapacity
from .masks import CapabilityFlags, MtuMask

_HEADER = struct.Struct("!HH")
_RECORD = struct.Struct("!BBBBIIHHHHIHHI")
assert _RECORD.size == 32


def encode_capabilities(catalog: CapabilityCatalog, capacity: PrismCapacity) -> bytes:
    if len(catalog.records) > 65535:
        raise ValueError("too many capability records")
    entries: list[bytes] = []
    for record in catalog.records:
        mtu_mask = MtuMask.of(record.mtus)
        flags = CapabilityFlags(0)
        if capacity.shared_port_demux:
            flags |= CapabilityFlags.SHARED_PORT_DEMUX
        if capacity.multi_node_roles:
            flags |= CapabilityFlags.MULTI_NODE_ROLES
        entries.append(
            _RECORD.pack(
                int(record.input_format),
                int(record.accumulator),
                int(record.partial_wire),
                int(record.output_format),
                record.maximum_original_terms,
                record.maximum_vector_elements,
                record.maximum_kulisch_bits,
                mtu_mask,
                min(record.maximum_window_intervals, capacity.window_intervals),
                min(
                    record.maximum_replay_frames_per_binding,
                    record.maximum_window_intervals,
                    capacity.window_intervals,
                ),
                min(record.maximum_window_bytes, capacity.window_bytes),
                capacity.max_children,
                capacity.max_endpoints,
                flags,
            )
        )
    return _HEADER.pack(len(entries), 0) + b"".join(entries)


def encode_capability_pages(
    catalog: CapabilityCatalog, capacity: PrismCapacity, *, mtu: int
) -> tuple[bytes, ...]:
    maximum_records = (mtu - 2 - 32 - _HEADER.size) // _RECORD.size
    if maximum_records <= 0:
        raise ValueError("MTU cannot carry one capability record")
    pages = tuple(
        encode_capabilities(
            CapabilityCatalog(catalog.records[index : index + maximum_records]), capacity
        )
        for index in range(0, len(catalog.records), maximum_records)
    )
    if len(pages) > 255:
        raise ValueError("capability response exceeds fragment namespace")
    return pages


def decode_capabilities(data: bytes) -> tuple[CapabilityCatalog, PrismCapacity]:
    if len(data) < _HEADER.size:
        raise ValueError("truncated capability response")
    count, reserved = _HEADER.unpack_from(data)
    if reserved or count == 0 or len(data) != _HEADER.size + count * _RECORD.size:
        raise ValueError("invalid capability response count or length")
    records: list[CapabilityRecord] = []
    capacity: PrismCapacity | None = None
    for index in range(count):
        (
            input_format,
            accumulator,
            partial_wire,
            output_format,
            max_terms,
            max_elements,
            max_bits,
            mtu_mask,
            max_intervals,
            max_replay_frames,
            max_bytes,
            max_children,
            max_endpoints,
            flags,
        ) = _RECORD.unpack_from(data, _HEADER.size + index * _RECORD.size)
        try:
            flags, mtu_mask = CapabilityFlags(flags), MtuMask(mtu_mask)
        except ValueError as error:
            raise ValueError("invalid capability flags or MTU mask") from error
        if not 0 < max_replay_frames <= max_intervals or not mtu_mask:
            raise ValueError("invalid capability replay depth or MTU mask")
        record_capacity = PrismCapacity(
            max_children=max_children,
            max_endpoints=max_endpoints,
            window_intervals=max_intervals,
            window_bytes=max_bytes,
            shared_port_demux=CapabilityFlags.SHARED_PORT_DEMUX in flags,
            multi_node_roles=CapabilityFlags.MULTI_NODE_ROLES in flags,
        )
        if capacity is None:
            capacity = record_capacity
        elif capacity != record_capacity:
            raise ValueError("capability records disagree on node resources")
        records.append(
            CapabilityRecord(
                input_format=ConcreteFormat(input_format),
                accumulator=AccumulatorPolicy(accumulator),
                partial_wire=PartialWirePolicy(partial_wire),
                output_format=ResultWirePolicy(output_format),
                maximum_original_terms=max_terms,
                maximum_vector_elements=max_elements,
                maximum_kulisch_bits=max_bits,
                mtus=mtu_mask.mtus,
                maximum_window_intervals=max_intervals,
                maximum_window_bytes=max_bytes,
                maximum_replay_frames_per_binding=max_replay_frames,
            )
        )
    assert capacity is not None
    return CapabilityCatalog(tuple(records)), capacity
