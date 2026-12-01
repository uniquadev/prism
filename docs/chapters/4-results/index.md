---
description: "PRISM results: throughput and latency in simulation and on the Alveo U280, traffic savings and FPGA resources."
---

# 4. Results

The evaluation asks four questions: how quickly the SINGLE node processes a
collective, whether the same results hold on a real card, how much traffic an
exact result requires, and how much FPGA logic the current core uses. These pages bring together the measurements and figures
from the thesis evaluation chapter.

<div class="results-highlights" markdown="1">

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">RTL simulation</span>
<span class="results-highlight__value">≥ 100 Gbit/s</span>

On every input and output of the U280 profile, for all 24 format pairs; the
slowest stream, FP32 DATA, sustains 100.98 Gbit/s.

[Performance →](performance.md#line-rate-of-the-u280-profile)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">U280 board</span>
<span class="results-highlight__value">80 / 80 correct</span>

The same reductions on a real Alveo U280 at 250 MHz, with RESULT frames close
to the 100 Gbit/s line rate.

[Performance →](performance.md#on-the-u280-board)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">Software estimate</span>
<span class="results-highlight__value">87.2–93.4%</span>

Fewer RESULT-frame bytes with AUTO + adaptive compression than uniform Kulisch,
across the four evaluated workload vectors.

[Traffic →](traffic.md)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">FPGA implementation</span>
<span class="results-highlight__value">40.48% LUTs</span>

Post-route use of the one-port U280 board build, which meets timing at 250 MHz
with an estimated 13.5 W on chip.

[Implementation →](resources.md)

</div>

</div>

## Reading the results

| Section | What it establishes |
| --- | --- |
| [Performance](performance.md) | DATA and RESULT throughput, AllReduce response time, final-contribution latency, the line rate of the U280 profile, and the same reductions in simulation and on the card. |
| [Traffic](traffic.md) | Native AUTO packet savings and workload-dependent superaccumulator compression. |
| [Implementation](resources.md) | Timing, placement, utilization, and power of the U280 board build. |

The performance figures come from RTL simulation and, in the last section of
their page, from a real card. Compression is a software study of a proposed
protocol extension. Resource figures come from FPGA implementation reports.
Line-rate input on the card, its power, and multi-switch operation remain part
of the [hardware work](../5-future-works/hardware.md).

The graphs are the thesis figures, supplied here as zoomable vectors in
English and Italian, plus the LUT and power budget of the board build. Each page states the configuration and accounting rules
beside its figures.
