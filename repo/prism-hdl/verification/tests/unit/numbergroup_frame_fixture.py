"""A stable DATA frame template for NumberGroup sender tests."""

from __future__ import annotations

from prism_ccl.domain.ethernet import MacAddress
from prism_ccl.domain.model import OperationKey
from prism_ccl.wire.data import DataPacket, NumberGroup, PacketClass, encode_data_frame

OPERATION = OperationKey(
    job_id=0x0102030405060708,
    group_id=0x1122,
    operation_id=0x5566,
    group_generation=0x3344,
    operation_generation=0x778899AA,
)
DESTINATION = MacAddress("00:11:22:33:44:55")
SOURCE = MacAddress("66:77:88:99:aa:bb")


def frame(packet_id: int, first: int, groups: tuple[NumberGroup, ...], *, last: bool) -> bytes:
    return encode_data_frame(
        DataPacket(
            packet_class=PacketClass.DATA,
            operation=OPERATION,
            source_endpoint=1,
            destination_endpoint=2,
            stream_id=3,
            packet_id=packet_id,
            first_element=first,
            groups=groups,
            last=last,
        ),
        destination_mac=DESTINATION,
        source_mac=SOURCE,
        mtu=576,
        kulisch_bits=320,
    )
