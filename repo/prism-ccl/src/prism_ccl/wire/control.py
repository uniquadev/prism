"""Transactional in-band AM command and context-record codec."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from enum import IntEnum

from ..domain.ethernet import CONTROL_ENDPOINT, NO_ENDPOINT, MacAddress
from ..domain.model import (
    AccumulatorPolicy,
    CollectiveKind,
    ConcreteFormat,
    NodeRole,
    OperationKey,
    PartialWirePolicy,
    ResultWirePolicy,
)
from .data import (
    CLASS_HEADER_OFFSET,
    CONTROL_WORD_BYTES,
    MIN_ETHERNET_FRAME_BYTES,
    PacketClass,
    build_frame,
    is_frame_of,
)
from .masks import BindingFlags, FormatMask

CONTROL_HEADER_BYTES = 32
# A CONTROL body starts after the Ethernet header, the control word and the header.
CONTROL_BODY_OFFSET = CLASS_HEADER_OFFSET + CONTROL_HEADER_BYTES
CONTEXT_FIXED_BYTES = 48
ENDPOINT_BINDING_BYTES = 24
_CONTROL = struct.Struct("!QHHHIIHHBBHBB")
_CONTEXT = struct.Struct("!BBBBHIHI IHHBBBBBBH")
_CONTEXT_EXTENSION = struct.Struct("!6sHI B3s")
_BINDING = struct.Struct("!HHHBB6sHIB3s")
assert _CONTROL.size == CONTROL_HEADER_BYTES
assert _CONTEXT.size == 32
assert _CONTEXT_EXTENSION.size == 16
assert _BINDING.size == ENDPOINT_BINDING_BYTES


class ControlCommand(IntEnum):
    STAGE = 0x01
    COMMIT = 0x02
    COMPLETE = 0x03
    RELEASE = 0x04
    ACK = 0x05
    ABORT = 0x06
    CAPS_QUERY = 0x07
    CAPS_RESPONSE = 0x08


class ControlStatus(IntEnum):
    OK = 0
    INVALID = 1
    UNSUPPORTED = 2
    NO_RESOURCE = 3
    BAD_STATE = 4
    STALE_GENERATION = 5
    TRANSACTION_CONFLICT = 6
    BINDING_INVALID = 7


class PeerKind(IntEnum):
    RANK = 1
    PRISM = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class EndpointBindingRecord:
    local_endpoint: int
    peer_endpoint: int
    local_port: int
    peer_kind: PeerKind
    peer_mac: MacAddress
    rank_id: int | None
    original_terms: int
    formats: frozenset[ConcreteFormat]
    result_enabled: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "peer_mac", MacAddress(self.peer_mac))

    def pack(self) -> bytes:
        if (
            not 0 <= self.local_endpoint < NO_ENDPOINT
            or not 0 <= self.peer_endpoint < NO_ENDPOINT
            or not 0 <= self.local_port < 1 << 16
            or not 0 <= self.original_terms < 1 << 32
            or not self.formats
        ):
            raise ValueError("invalid endpoint binding")
        if self.peer_kind == PeerKind.RANK:
            if (
                self.rank_id is None
                or not 0 <= self.rank_id < NO_ENDPOINT
                or self.original_terms != 1
            ):
                raise ValueError("rank binding needs one identified original term")
            if len(self.formats) != 1 or ConcreteFormat.KULISCH in self.formats:
                raise ValueError("rank binding needs one native format")
        elif self.rank_id is not None:
            raise ValueError("PRISM binding cannot have a rank ID")
        return _BINDING.pack(
            self.local_endpoint,
            self.peer_endpoint,
            self.local_port,
            int(self.peer_kind),
            BindingFlags.RESULT_ENABLED if self.result_enabled else BindingFlags(0),
            self.peer_mac,
            NO_ENDPOINT if self.rank_id is None else self.rank_id,
            self.original_terms,
            FormatMask.of(self.formats),
            bytes(3),
        )

    @classmethod
    def unpack(cls, data: bytes) -> EndpointBindingRecord:
        if len(data) != ENDPOINT_BINDING_BYTES:
            raise ValueError("truncated endpoint binding")
        local, peer, port, kind, flags, mac, rank, terms, mask, reserved = _BINDING.unpack(data)
        if reserved != bytes(3):
            raise ValueError("noncanonical endpoint binding")
        binding = cls(
            local_endpoint=local,
            peer_endpoint=peer,
            local_port=port,
            peer_kind=PeerKind(kind),
            peer_mac=MacAddress(mac),
            rank_id=None if rank == NO_ENDPOINT else rank,
            original_terms=terms,
            formats=FormatMask(mask).formats,
            result_enabled=BindingFlags.RESULT_ENABLED in BindingFlags(flags),
        )
        if binding.pack() != data:
            raise ValueError("noncanonical endpoint binding")
        return binding


@dataclass(frozen=True, slots=True, kw_only=True)
class ContextRecord:
    role: NodeRole
    parent_endpoint: int | None
    child_endpoints: tuple[int, ...]
    result_endpoints: tuple[int, ...]
    original_terms: int
    window_intervals: int
    window_bytes: int
    element_count: int
    kulisch_bits: int
    mtu: int
    accumulator: AccumulatorPolicy
    partial_wire: PartialWirePolicy
    output_format: ResultWirePolicy
    accepted_formats: frozenset[ConcreteFormat]
    kind: CollectiveKind
    manager_mac: MacAddress
    manager_port: int
    maximum_original_terms: int
    rank_formats: frozenset[ConcreteFormat]
    bindings: tuple[EndpointBindingRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "manager_mac", MacAddress(self.manager_mac))

    def pack(self) -> bytes:
        if not 1 <= len(self.child_endpoints) <= 255 or len(self.result_endpoints) > 255:
            raise ValueError("context child/result counts exceed one-byte fields")
        if not self.accepted_formats:
            raise ValueError("context must advertise concrete accepted formats")
        for name, bits in (
            ("original_terms", 32),
            ("window_intervals", 16),
            ("window_bytes", 32),
            ("element_count", 32),
            ("kulisch_bits", 16),
            ("mtu", 16),
        ):
            if not 0 <= getattr(self, name) < 1 << bits:
                raise ValueError(f"context {name} exceeds {bits} bits")
        if (
            not 0 <= self.manager_port < 1 << 16
            or not 1 <= self.maximum_original_terms < 1 << 32
            or not self.rank_formats
            or ConcreteFormat.KULISCH in self.rank_formats
        ):
            raise ValueError("invalid context management or rank format fields")
        if len(set(self.child_endpoints)) != len(self.child_endpoints):
            raise ValueError("duplicate child endpoint")
        for endpoint in (*self.child_endpoints, *self.result_endpoints):
            if not 0 <= endpoint < NO_ENDPOINT:
                raise ValueError("context endpoint exceeds 16-bit namespace")
        parent = NO_ENDPOINT if self.parent_endpoint is None else self.parent_endpoint
        if self.parent_endpoint is not None and not 0 <= parent < NO_ENDPOINT:
            raise ValueError("invalid parent endpoint")
        fixed = _CONTEXT.pack(
            int(self.role),
            len(self.child_endpoints),
            len(self.result_endpoints),
            0,
            parent,
            self.original_terms,
            self.window_intervals,
            self.window_bytes,
            self.element_count,
            self.kulisch_bits,
            self.mtu,
            int(AccumulatorPolicy(self.accumulator)),
            int(self.partial_wire),
            int(self.output_format),
            FormatMask.of(self.accepted_formats),
            int(self.kind),
            0,
            0,
        )
        expected = (
            *(() if self.parent_endpoint is None else (self.parent_endpoint,)),
            *self.child_endpoints,
        )
        if tuple(binding.local_endpoint for binding in self.bindings) != expected:
            raise ValueError("binding order must be parent then children")
        if tuple(endpoint for endpoint in self.result_endpoints) != tuple(
            binding.local_endpoint
            for binding in self.bindings
            if binding.result_enabled and binding.local_endpoint in self.child_endpoints
        ):
            raise ValueError("result endpoints disagree with bindings")
        extension = _CONTEXT_EXTENSION.pack(
            self.manager_mac,
            self.manager_port,
            self.maximum_original_terms,
            FormatMask.of(self.rank_formats),
            b"\0\0\0",
        )
        return (
            fixed
            + extension
            + b"".join(
                endpoint.to_bytes(2, "big")
                for endpoint in (*self.child_endpoints, *self.result_endpoints)
            )
            + b"".join(binding.pack() for binding in self.bindings)
        )

    @classmethod
    def unpack(cls, data: bytes) -> ContextRecord:
        if len(data) < CONTEXT_FIXED_BYTES:
            raise ValueError("truncated context record")
        (
            role,
            child_count,
            result_count,
            flags,
            parent,
            original_terms,
            window_intervals,
            window_bytes,
            element_count,
            kulisch_bits,
            mtu,
            accumulator,
            partial_wire,
            output_format,
            accepted_mask,
            kind,
            reserved8,
            reserved16,
        ) = _CONTEXT.unpack_from(data)
        if flags or reserved8 or reserved16 or child_count == 0:
            raise ValueError("invalid context reserved fields or child count")
        binding_count = child_count + int(parent != NO_ENDPOINT)
        if (
            len(data)
            != CONTEXT_FIXED_BYTES
            + 2 * (child_count + result_count)
            + ENDPOINT_BINDING_BYTES * binding_count
        ):
            raise ValueError("context endpoint count disagrees with payload")
        manager_mac, manager_port, maximum_terms, rank_mask, extension_reserved = (
            _CONTEXT_EXTENSION.unpack_from(data, 32)
        )
        if FormatMask.KULISCH in FormatMask(rank_mask) or extension_reserved != b"\0\0\0":
            raise ValueError("invalid context extension")
        endpoint_end = CONTEXT_FIXED_BYTES + 2 * (child_count + result_count)
        endpoint_bytes = data[CONTEXT_FIXED_BYTES:endpoint_end]
        endpoints = tuple(
            int.from_bytes(endpoint_bytes[index : index + 2], "big")
            for index in range(0, len(endpoint_bytes), 2)
        )
        record = cls(
            role=NodeRole(role),
            parent_endpoint=None if parent == NO_ENDPOINT else parent,
            child_endpoints=endpoints[:child_count],
            result_endpoints=endpoints[child_count:],
            original_terms=original_terms,
            window_intervals=window_intervals,
            window_bytes=window_bytes,
            element_count=element_count,
            kulisch_bits=kulisch_bits,
            mtu=mtu,
            accumulator=AccumulatorPolicy(accumulator),
            partial_wire=PartialWirePolicy(partial_wire),
            output_format=ResultWirePolicy(output_format),
            accepted_formats=FormatMask(accepted_mask).formats,
            kind=CollectiveKind(kind),
            manager_mac=MacAddress(manager_mac),
            manager_port=manager_port,
            maximum_original_terms=maximum_terms,
            rank_formats=FormatMask(rank_mask).formats,
            bindings=tuple(
                EndpointBindingRecord.unpack(data[offset : offset + ENDPOINT_BINDING_BYTES])
                for offset in range(endpoint_end, len(data), ENDPOINT_BINDING_BYTES)
            ),
        )
        if record.pack() != data:
            raise ValueError("noncanonical context record")
        return record


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlPacket:
    """One CONTROL message; managers and nodes talk between control endpoints."""

    operation: OperationKey
    command: ControlCommand
    transaction_id: int
    status: ControlStatus = ControlStatus.OK
    source_endpoint: int = CONTROL_ENDPOINT
    destination_endpoint: int = CONTROL_ENDPOINT
    body: bytes = b""
    fragment_index: int = 0
    fragment_count: int = 1

    def __post_init__(self) -> None:
        object.__setattr__(self, "command", ControlCommand(self.command))
        object.__setattr__(self, "status", ControlStatus(self.status))
        for name, bits in (
            ("transaction_id", 32),
            ("source_endpoint", 16),
            ("destination_endpoint", 16),
            ("fragment_index", 8),
            ("fragment_count", 8),
        ):
            value = getattr(self, name)
            if not 0 <= value < 1 << bits:
                raise ValueError(f"{name} exceeds {bits} bits")
        if len(self.body) >= 1 << 16:
            raise ValueError("control body exceeds 16-bit length")
        if self.fragment_count == 0 or self.fragment_index >= self.fragment_count:
            raise ValueError("invalid control fragment index/count")
        if self.command != ControlCommand.CAPS_RESPONSE and (
            self.fragment_index != 0 or self.fragment_count != 1
        ):
            raise ValueError("only capability responses can be fragmented")
        if self.command == ControlCommand.STAGE:
            ContextRecord.unpack(self.body)
        elif self.command == ControlCommand.CAPS_RESPONSE:
            from .capabilities import decode_capabilities

            decode_capabilities(self.body)
        elif self.body:
            raise ValueError("only STAGE and CAPS_RESPONSE carry a body")


def encode_control_frame(
    packet: ControlPacket, *, destination_mac: MacAddress, source_mac: MacAddress, mtu: int
) -> bytes:
    if not 576 <= mtu <= 9216 or 2 + CONTROL_HEADER_BYTES + len(packet.body) > mtu:
        raise ValueError("control packet exceeds negotiated MTU")
    header = _CONTROL.pack(
        packet.operation.job_id,
        packet.operation.group_id,
        packet.operation.group_generation,
        packet.operation.operation_id,
        packet.operation.operation_generation,
        packet.transaction_id,
        packet.source_endpoint,
        packet.destination_endpoint,
        int(packet.command),
        packet.status,
        len(packet.body),
        packet.fragment_index,
        packet.fragment_count,
    )
    return build_frame(
        PacketClass.CONTROL,
        header + packet.body,
        destination_mac=destination_mac,
        source_mac=source_mac,
    )


def decode_control_frame(frame: bytes, *, mtu: int) -> ControlPacket:
    if len(frame) < max(MIN_ETHERNET_FRAME_BYTES, CONTROL_BODY_OFFSET):
        raise ValueError("truncated CONTROL frame")
    if not is_frame_of(frame, PacketClass.CONTROL):
        raise ValueError("invalid CONTROL frame type or version")
    (
        job_id,
        group_id,
        group_generation,
        operation_id,
        operation_generation,
        transaction_id,
        source_endpoint,
        destination_endpoint,
        command,
        status,
        body_bytes,
        fragment_index,
        fragment_count,
    ) = _CONTROL.unpack_from(frame, CLASS_HEADER_OFFSET)
    end = CONTROL_BODY_OFFSET + body_bytes
    if CONTROL_WORD_BYTES + CONTROL_HEADER_BYTES + body_bytes > mtu or len(frame) < end:
        raise ValueError("invalid CONTROL length")
    if len(frame) > max(MIN_ETHERNET_FRAME_BYTES, end) or any(frame[end:]):
        raise ValueError("invalid Ethernet padding")
    return ControlPacket(
        operation=OperationKey(
            job_id=job_id,
            group_id=group_id,
            group_generation=group_generation,
            operation_id=operation_id,
            operation_generation=operation_generation,
        ),
        command=ControlCommand(command),
        transaction_id=transaction_id,
        status=ControlStatus(status),
        source_endpoint=source_endpoint,
        destination_endpoint=destination_endpoint,
        body=frame[CONTROL_BODY_OFFSET:end],
        fragment_index=fragment_index,
        fragment_count=fragment_count,
    )
