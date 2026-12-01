from __future__ import annotations

import pytest

from prism_ccl.domain.ethernet import MacAddress
from prism_ccl.domain.model import (
    AccumulatorPolicy,
    CollectiveKind,
    ConcreteFormat,
    OperationKey,
    PartialWirePolicy,
)
from prism_ccl.wire.control import (
    ContextRecord,
    ControlCommand,
    ControlPacket,
    EndpointBindingRecord,
    NodeRole,
    PeerKind,
    decode_control_frame,
    encode_control_frame,
)
from prism_ccl.wire.progress import (
    ProgressPacket,
    ProgressStatus,
    decode_progress_frame,
    encode_progress_frame,
)

KEY = OperationKey(job_id=1, group_id=2, operation_id=4, group_generation=3, operation_generation=5)
DST = MacAddress("00:11:22:33:44:55")
SRC = MacAddress("66:77:88:99:aa:bb")


def test_stage_context_is_canonical_and_atomic() -> None:
    record = ContextRecord(
        role=NodeRole.ROOT,
        parent_endpoint=None,
        child_endpoints=(10, 11),
        result_endpoints=(10,),
        original_terms=4,
        window_intervals=8,
        window_bytes=8192,
        element_count=16,
        kulisch_bits=280,
        mtu=1500,
        accumulator=AccumulatorPolicy.KULISCH_FIXED,
        partial_wire=PartialWirePolicy.AUTO,
        output_format=ConcreteFormat.FP32,
        accepted_formats=frozenset({ConcreteFormat.FP16, ConcreteFormat.KULISCH}),
        kind=CollectiveKind.REDUCE,
        manager_mac=SRC,
        manager_port=1,
        maximum_original_terms=4,
        rank_formats=frozenset({ConcreteFormat.FP16}),
        bindings=(
            EndpointBindingRecord(
                local_endpoint=10,
                peer_endpoint=1,
                local_port=2,
                peer_kind=PeerKind.RANK,
                peer_mac=MacAddress.local(1),
                rank_id=0,
                original_terms=1,
                formats=frozenset({ConcreteFormat.FP16}),
                result_enabled=True,
            ),
            EndpointBindingRecord(
                local_endpoint=11,
                peer_endpoint=1,
                local_port=3,
                peer_kind=PeerKind.PRISM,
                peer_mac=MacAddress.local(2),
                rank_id=None,
                original_terms=3,
                formats=frozenset({ConcreteFormat.KULISCH}),
            ),
        ),
    )
    packet = ControlPacket(
        operation=KEY,
        command=ControlCommand.STAGE,
        transaction_id=99,
        source_endpoint=1,
        destination_endpoint=2,
        body=record.pack(),
    )
    frame = encode_control_frame(packet, destination_mac=DST, source_mac=SRC, mtu=1500)
    assert decode_control_frame(frame, mtu=1500) == packet
    assert ContextRecord.unpack(packet.body) == record
    invalid = bytearray(frame)
    invalid[48 + 3] = 1  # context reserved flags
    with pytest.raises(ValueError):
        decode_control_frame(bytes(invalid), mtu=1500)


def test_progress_acks_holes_and_credits() -> None:
    packet = ProgressPacket(
        operation=KEY,
        source_endpoint=2,
        destination_endpoint=1,
        stream_id=3,
        packet_id=7,
        cumulative_element=100,
        credit_intervals=4,
        credit_bytes=4096,
        status=ProgressStatus.RETRY,
        holes=((100, 110), (120, 130)),
    )
    frame = encode_progress_frame(packet, destination_mac=DST, source_mac=SRC, mtu=1500)
    assert decode_progress_frame(frame, mtu=1500) == packet
    bad = bytearray(frame)
    bad[59] = 1  # PROGRESS reserved header byte, not a hole byte
    with pytest.raises(ValueError, match="reserved"):
        decode_progress_frame(bytes(bad), mtu=1500)


def test_control_ethernet_padding_must_be_zero() -> None:
    packet = ControlPacket(
        operation=KEY,
        command=ControlCommand.ACK,
        transaction_id=99,
        source_endpoint=1,
        destination_endpoint=2,
    )
    frame = bytearray(encode_control_frame(packet, destination_mac=DST, source_mac=SRC, mtu=1500))
    assert len(frame) == 60
    frame[-1] = 1
    with pytest.raises(ValueError, match="padding"):
        decode_control_frame(bytes(frame), mtu=1500)
    with pytest.raises(ValueError, match="truncated"):
        decode_control_frame(bytes(frame[:59]), mtu=1500)


def test_progress_requires_complete_minimum_frame_and_encodable_holes() -> None:
    packet = ProgressPacket(
        operation=KEY,
        source_endpoint=2,
        destination_endpoint=1,
        stream_id=3,
        packet_id=7,
        cumulative_element=0,
        credit_intervals=1,
        credit_bytes=1500,
        status=ProgressStatus.ACCEPTED,
    )
    frame = encode_progress_frame(packet, destination_mac=DST, source_mac=SRC, mtu=1500)
    with pytest.raises(ValueError, match="truncated"):
        decode_progress_frame(frame[:59], mtu=1500)
    with pytest.raises(ValueError, match="gap"):
        ProgressPacket(
            operation=KEY,
            source_endpoint=2,
            destination_endpoint=1,
            stream_id=3,
            packet_id=7,
            cumulative_element=0,
            credit_intervals=1,
            credit_bytes=1500,
            status=ProgressStatus.ACCEPTED,
            holes=((0, 1 << 32),),
        )
