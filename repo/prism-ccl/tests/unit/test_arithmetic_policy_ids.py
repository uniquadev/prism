"""Arithmetic policy IDs are explicit and unknown values are rejected."""

from dataclasses import replace

import pytest

from prism_ccl.domain.capabilities import single_rtl_capabilities, software_capabilities
from prism_ccl.domain.ethernet import MacAddress
from prism_ccl.domain.model import (
    AccumulatorPolicy,
    CollectiveKind,
    ConcreteFormat,
    OperationConfig,
    OperationKey,
    PartialWirePolicy,
    ResultWirePolicy,
)
from prism_ccl.wire.control import ContextRecord, EndpointBindingRecord, NodeRole, PeerKind


def _record() -> ContextRecord:
    formats = frozenset({ConcreteFormat.FP32})
    return ContextRecord(
        role=NodeRole.SINGLE,
        parent_endpoint=None,
        child_endpoints=(10,),
        result_endpoints=(10,),
        original_terms=1,
        window_intervals=8,
        window_bytes=8192,
        element_count=1,
        kulisch_bits=280,
        mtu=1500,
        accumulator=AccumulatorPolicy.KULISCH_FIXED,
        partial_wire=PartialWirePolicy.AUTO,
        output_format=ConcreteFormat.FP32,
        accepted_formats=formats,
        kind=CollectiveKind.ALLREDUCE,
        manager_mac=MacAddress.local(0),
        manager_port=1,
        maximum_original_terms=1,
        rank_formats=formats,
        bindings=(
            EndpointBindingRecord(
                local_endpoint=10,
                peer_endpoint=1,
                local_port=2,
                peer_kind=PeerKind.RANK,
                peer_mac=MacAddress.local(1),
                rank_id=0,
                original_terms=1,
                formats=formats,
                result_enabled=True,
            ),
        ),
    )


def config(output: ResultWirePolicy) -> OperationConfig:
    return OperationConfig(
        OperationKey(job_id=1, group_id=1, operation_id=1),
        CollectiveKind.ALLREDUCE,
        (0, 1),
        64,
        AccumulatorPolicy.KULISCH_FIXED,
        PartialWirePolicy.KULISCH,
        output,
        None,
        2,
        280,
        1500,
    )


def test_only_assigned_policy_ids_are_advertised() -> None:
    assert {int(policy) for policy in AccumulatorPolicy} == {0x01, 0x80}
    assert int(AccumulatorPolicy.FP32_ARRIVAL) == 0x01
    assert int(AccumulatorPolicy.KULISCH_FIXED) == 0x80
    for catalog in (software_capabilities(), single_rtl_capabilities()):
        assert {int(record.accumulator) for record in catalog.records} == {0x01, 0x80}


def test_unassigned_policy_cannot_enter_operation_config() -> None:
    with pytest.raises(ValueError):
        AccumulatorPolicy(0x02)
    with pytest.raises(ValueError):
        replace(config(ResultWirePolicy.FP32), accumulator=0x02)


def test_unassigned_policy_is_rejected_in_context_both_directions() -> None:
    raw = bytearray(_record().pack())
    raw[24] = 0x02
    with pytest.raises(ValueError):
        ContextRecord.unpack(bytes(raw))
    with pytest.raises(ValueError):
        replace(_record(), accumulator=0x02).pack()
