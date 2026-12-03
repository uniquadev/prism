---
description: "Installare la libreria collettiva di PRISM ed eseguire gli esperimenti in simulazione e sulla scheda."
---

# 2.1 CCL ed esperimenti

Un esperimento descrive un carico di lavoro e raccoglie le osservazioni. La CCL
gestisce la codifica del protocollo e il ciclo di vita delle operazioni; il
backend gestisce l'esecuzione. Una build per il dispositivo definisce l'hardware
compilato. Tenere separate queste responsabilità evita di specificare due volte
le stesse capacità o le stesse dimensioni dei buffer.

## Esempio di comunicazione

Questo esempio parla con un nodo PRISM da un host Linux tramite raw Ethernet
(eseguilo come root). Chiede al nodo le sue capacità, poi esegue una riduzione a
due rank e verifica la somma. L'host fa da manager e da entrambi i rank; la build
per la U280 risponde alla richiesta con `ACK INVALID`, perché non pubblica record
di capacità.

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
    # Chiede al nodo le sue capacità: qualsiasi risposta prova che link e core funzionano.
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

    # Due rank riducono 4096 valori FP32; il rank 1 riceve la somma.
    scenario, binding, expected = reduction(
        ConcreteFormat.FP32,
        ResultWirePolicy.FP32,
        4096,
        key=OperationKey(job_id=time.time_ns(), group_id=1, operation_id=1),
    )
    outcome = await run_single(scenario, binding, link)
    print("result correct:", outcome.rank_values == {1: expected})


# L'interfaccia dell'host sul link del nodo, per esempio quella collegata alla U280.
with RawEthernetTransport({0: "eth0"}) as link:
    asyncio.run(main(link))
```

`prism-probe` e `prism-single` eseguono gli stessi due passi da riga di comando.

## Esempio di simulazione

Questo esempio esegue un `REDUCE(SUM)` a due rank su un nodo `SINGLE`, usando il
modello software dei pacchetti della CCL. Il risultato va a `rank0`.
`manager="am"` indica l'Aggregation Manager, ma non crea un nodo fisico per lui:
il suo indirizzo MAC e i suoi link vanno forniti come quelli dei rank.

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

Passando `CocotbSingleBackend(dut, prism_name="s")` si esegue lo stesso scenario
sull'RTL in simulazione; `repo/prism-hdl/verification/ccl/examples.py` contiene
un binding completo. I risultati nativi tornano in `rank_bits`, quelli Kulisch
esatti in `rank_values`.

## Esperimenti

`experiments/02-experiment-numbergroup-single` misura le riduzioni sull'RTL, e
`experiments/06-experiment-u280-board` esegue la stessa riduzione sulla top della
scheda simulata e su una scheda reale
([4.1 Prestazioni](../4-results/performance.md#sulla-scheda-u280)).
