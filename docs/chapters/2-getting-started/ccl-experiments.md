---
description: "Install the PRISM collective library and run the simulation and board experiments."
---

# 2.1 CCL and experiments

An experiment describes a workload and collects observations. The CCL owns
protocol encoding and operation lifecycle; the backend owns execution. A device
build defines the compiled hardware. Keeping those responsibilities separate
avoids specifying the same capabilities or buffer sizes twice.

## Communication example

This talks to a PRISM node from a Linux host over raw Ethernet (run it as
root). It asks the node for its capabilities, then runs a two-rank reduction
and checks the sum. The host plays the manager and both ranks; the U280 build
answers the query with `ACK INVALID`, since it advertises no capability records.

```python
import asyncio
import time

from prism_ccl.application.single import run_single
from prism_ccl.board import U280
from prism_ccl.cli.single_run import reduction
from prism_ccl.domain.model import ConcreteFormat, OperationKey, ResultWirePolicy
from prism_ccl.transport.raw import RawEthernetTransport
from prism_ccl.wire.control import (
    ControlCommand,
    ControlPacket,
    decode_control_frame,
    encode_control_frame,
)
from prism_ccl.wire.data import PacketClass


async def main(link: RawEthernetTransport) -> None:
    # Ask the node for its capabilities: any answer proves link and core work.
    query = ControlPacket(
        operation=OperationKey(job_id=1, group_id=1, operation_id=1),
        command=ControlCommand.CAPS_QUERY,
        transaction_id=1,
    )
    await link.send(
        0,
        encode_control_frame(query, destination_mac=U280.node, source_mac=U280.manager, mtu=1500),
    )
    answer = decode_control_frame(await link.receive(PacketClass.CONTROL, port=0), mtu=1500)
    print("node answered:", answer.command.name, answer.status.name)

    # Two ranks reduce 4096 FP32 values; rank 1 receives the sum.
    scenario, binding, expected = reduction(
        ConcreteFormat.FP32,
        ResultWirePolicy.FP32,
        4096,
        key=OperationKey(job_id=time.time_ns(), group_id=1, operation_id=1),
    )
    outcome = await run_single(scenario, binding, link)
    print("result correct:", outcome.rank_values == {1: expected})


# The host interface on the node's link, e.g. the one cabled to the U280.
with RawEthernetTransport({0: "eth0"}) as link:
    asyncio.run(main(link))
```

`prism-probe` and `prism-single` run the same two steps from the command line.

## Simulation example

This runs a two-rank `REDUCE(SUM)` on one `SINGLE` node through the CCL software
packet model. The result goes to `rank0`.
`manager="am"` names the Aggregation Manager but does not create a physical
node for it; its MAC address and links must be supplied like those of the ranks.

```python
import asyncio
import struct

from prism_ccl.domain.model import ConcreteFormat, TypedVector
from prism_ccl.domain.topology import CollectiveTree, LogicalEdge, LogicalNode
from prism_ccl.world import PrismWorld, SoftwareWorldBackend


def fp32(values):
    return TypedVector(
        format=ConcreteFormat.FP32,
        bits=tuple(struct.unpack("<I", struct.pack("<f", value))[0] for value in values),
    )


world = PrismWorld(manager="am")
world.add_node(name="am", mac=bytes.fromhex("020000000000"))
world.add_prism(name="switch", mac=bytes.fromhex("020000000003"))
world.connect(left="am", left_port=1, right="switch", right_port=1)

nodes = [LogicalNode(name="switch")]
edges = []
for rank in range(2):
    name = f"rank{rank}"
    world.add_node(name=name, mac=bytes([2, 0, 0, 0, 0, rank + 1]))
    world.connect(left=name, left_port=1, right="switch", right_port=rank + 2)
    nodes.append(LogicalNode(name=name, rank_id=rank))
    edges.append(
        LogicalEdge(
            child=name,
            parent="switch",
            child_endpoint=1,
            parent_endpoint=10 + rank,
            physical_path=(name, "switch"),
        )
    )

world.register_reduce(
    name="example",
    tree=CollectiveTree(root="switch", nodes=tuple(nodes), edges=tuple(edges)),
    management_paths={"switch": ("am", "switch")},
    vectors={0: fp32(values=[1, 2, 3]), 1: fp32(values=[4, 5, 6])},
    destination_rank=0,
)
result = asyncio.run(
    world.run_async("example", backend=SoftwareWorldBackend(world.capabilities))
)
assert result.rank_bits == {0: fp32(values=[5, 7, 9]).bits}
```

Passing `CocotbSingleBackend(dut, prism_name="s")` instead runs the same
scenario on the RTL in simulation; `repo/prism-hdl/verification/ccl/examples.py`
has a complete binding. Native results come back in `rank_bits`, exact Kulisch
ones in `rank_values`.

## Experiments

`experiments/02-experiment-numbergroup-single` measures reductions on the RTL,
and `experiments/06-experiment-u280-board` runs the same reduction on the
simulated board top and on a real card
([4.1 Performance](../4-results/performance.md#on-the-u280-board)).
