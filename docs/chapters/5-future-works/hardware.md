---
description: "Hardware work ahead for PRISM: line-rate input on the U280 and the multi-switch datapath."
---

# 5.1 Hardware

## Board testing

**Current evidence.** The one-port [U280 board build](../2-getting-started/u280.md)
meets timing at 250 MHz and runs on a real card at CloudLab. The same
reductions, run on the simulated board top and on the card, return correct
results on both, and the card sends RESULT frames close to the 100 Gbit/s line
rate ([measurements](../4-results/performance.md#on-the-u280-board)).

**Implementation.**

- Send DATA at line rate from a packet generator, such as TRex or DPDK,
  instead of the Python host.
- Find the cause of the mid-burst pauses of native and AUTO output on the
  card, which the simulated board top does not show.
- Build and test with RS-FEC on; the published bitstream has it off.

**Evaluation.** Measure the input rate, the latency at the card and the power
on the board, and compare them with the RTL simulation.

## Multi-switch

**Current evidence.** The integrated datapath implements the `SINGLE` scenario with directly
attached ranks. Exact partial generation, merge, and the tile-wide `AUTO` partial
sender have separate RTL verification.

**Implementation.** Integrate those blocks for multi-switch scenarios and add:

- forwarding and routing of partial sums and results;
- hop-by-hop reliability;
- safe draining of in-flight traffic during cancellation;
- virtual output queues and a crossbar for a general forwarding fabric.

**Evaluation.** Verify the complete collective across switches, including
backpressure, completion, and cancellation. Measure partial traffic and
end-to-end performance for different tree configurations.

The [architecture documentation](../3-architecture/2.pipeline.md) identifies
the implemented path and the forwarding resources that remain to be added.
