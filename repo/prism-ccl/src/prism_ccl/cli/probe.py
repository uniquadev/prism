"""Check that a PRISM node on the wire answers: send capability queries and
print every PRISM frame that comes back (Linux, root).

    sudo prism-probe --interface enp134s0f0              # query, wait 2 s
    sudo prism-probe --interface enp134s0f0 --listen 30  # only listen

The U280 board build answers a CAPS_QUERY from its manager with a CONTROL ACK
(status INVALID: it advertises no capability records). Any frame from the
node's address shows that the link, the switch path and the core work.
"""

from __future__ import annotations

import argparse
import sys
import time

from ..board import U280
from ..domain.ethernet import MacAddress
from ..domain.model import OperationKey
from ..wire.control import ControlCommand, ControlPacket, decode_control_frame, encode_control_frame
from ..wire.data import ETHERTYPE, PacketClass

# The query names no operation: the node answers it outside any context.
PROBE_KEY = OperationKey(job_id=1, group_id=1, operation_id=1)


def describe(frame: bytes) -> str:
    """One line for a PRISM frame: addresses, class and, for CONTROL, the message."""
    head = f"{MacAddress(frame[6:12])} -> {MacAddress(frame[:6])}, {len(frame)} bytes"
    try:
        packet_class = PacketClass(frame[15])
    except (IndexError, ValueError):
        return f"{head}, unknown class"
    if packet_class != PacketClass.CONTROL:
        return f"{head}, {packet_class.name}"
    try:
        packet = decode_control_frame(frame, mtu=1500)
    except ValueError as error:
        return f"{head}, CONTROL (undecodable: {error})"
    return (
        f"{head}, CONTROL {packet.command.name} {packet.status.name} "
        f"transaction {packet.transaction_id}"
    )


def main(argv: list[str] | None = None) -> int:
    from ..transport.raw import open_interface

    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--interface", required=True, help="host interface on the node's link")
    parser.add_argument("--node-mac", type=MacAddress, default=U280.node)
    parser.add_argument("--manager-mac", type=MacAddress, default=U280.manager)
    parser.add_argument("--count", type=int, default=3, help="queries to send")
    parser.add_argument("--wait", type=float, default=2.0, help="seconds to wait for answers")
    parser.add_argument("--listen", type=float, help="send nothing, listen this many seconds")
    arguments = parser.parse_args(argv)

    raw = open_interface(arguments.interface)
    if arguments.listen is None:
        for transaction in range(1, arguments.count + 1):
            query = ControlPacket(
                operation=PROBE_KEY,
                command=ControlCommand.CAPS_QUERY,
                transaction_id=transaction,
            )
            frame = encode_control_frame(
                query,
                destination_mac=arguments.node_mac,
                source_mac=arguments.manager_mac,
                mtu=1500,
            )
            raw.send(frame)
            print(f"sent    {describe(frame)}")
    window = arguments.wait if arguments.listen is None else arguments.listen

    answers = 0
    deadline = time.monotonic() + window
    while (left := deadline - time.monotonic()) > 0:
        raw.settimeout(left)
        try:
            frame = raw.recv(2048)
        except TimeoutError:
            break
        if len(frame) < 16 or int.from_bytes(frame[12:14], "big") != ETHERTYPE:
            continue
        if frame[6:12] == arguments.manager_mac:
            continue  # a query of ours, seen on its way out
        answers += 1
        print(f"answer  {describe(frame)}")
    raw.close()

    if answers:
        print(f"{answers} PRISM frame(s) received: the node is alive.")
        return 0
    print("No PRISM frame received. Check the carrier (ethtool <interface>) and watch the wire:")
    print("    tcpdump -i <interface> -e ether proto 0x88b5")
    return 1


if __name__ == "__main__":
    sys.exit(main())
