---
description: "PRISM throughput and latency in RTL simulation, and the same reductions measured on a real Alveo U280 at 100 GbE."
---

# 4.1 Performance

The SINGLE datapath is evaluated in RTL simulation with a 4 ns period.
Throughput and AllReduce response use two ranks on separate ports;
final-contribution latency uses eight ranks on one full-duplex port. These
first four sections use the two-port core with both arithmetic paths. The
[fifth](#line-rate-of-the-u280-profile) repeats the rate measurements on the
one-port U280 profile, and the [last](#on-the-u280-board) runs its bitstream
on the card.

!!! info "Simulation or board"

    The first five sections come from RTL simulation of the core, with a 4 ns
    clock period. Only the [last section](#on-the-u280-board) measures a real
    Alveo U280, next to a simulation of the same board build.

## DATA throughput

With 4096 elements per rank and Kulisch accumulation, INT8 reaches **13.65
billion elements/s per port**, compared with **3.26 billion** for FP32. The
element rates reflect the number of values packed into each beat at similar
numeric bit rates.

<figure id="fig-data-throughput" class="results-figure" markdown="span">

![Accepted DATA elements per second per port, by input format.](../../assets/images/evaluation/throughput_elements-en.svg){ loading=lazy }

<figcaption>RTL simulation. Two ranks, separate ports, 4096 elements per rank. Short marks show
the ideal 128 Gbit/s AXI rate converted to elements/s for each input width.
Frame headers are excluded from the DATA value rate.</figcaption>
</figure>

## RESULT throughput

For the same FP32 inputs, the aggregate frame rate reaches **110.5 Gbit/s with
AUTO**, 121.5 Gbit/s with FP32 output, and 124.3 Gbit/s with Kulisch output.
Packetization and format selection contribute to the difference. A higher
frame-byte rate does not by itself imply less traffic for a collective: that
comparison is made on the [traffic page](traffic.md).

<figure id="fig-result-throughput" class="results-figure" markdown="span">

![Aggregate RESULT-frame throughput for AUTO, FP32, and Kulisch output.](../../assets/images/evaluation/throughput_result-en.svg){ loading=lazy }

<figcaption>RTL simulation. Two ranks, 4096 FP32 elements per rank, Kulisch accumulation.
Throughput counts all RESULT-frame bytes over the output window and aggregates
the two ports. The reference line is the ideal AXI limit used in the thesis.</figcaption>
</figure>

## AllReduce response

Response time includes setup and runs from the first STAGE transmission to the
last RESULT beat accepted by the last destination. Setup stays at 141 cycles.
With Kulisch, total time grows from 196 cycles at 64 elements to 673 at 4096;
FP32_ARRIVAL takes 203 and 683 cycles. At 4096 elements, these correspond to
**2.69 µs and 2.73 µs** at the assumed 4 ns period.

<figure id="fig-collective-response" class="results-figure" markdown="span">

![AllReduce response time versus vector length for Kulisch and FP32-arrival accumulation.](../../assets/images/evaluation/response_by_length-en.svg){ loading=lazy }

<figcaption>RTL simulation. Two FP32 ranks, AUTO output. The horizontal axis
shows the four measured lengths (64, 256, 1024 and 4096) on a logarithmic
scale.</figcaption>
</figure>

## Final-contribution latency

Here the first seven contributions are already present. The measured interval
starts at the last accepted DATA beat of the eighth contribution and ends at
the first accepted outgoing RESULT beat.

For FP32 inputs, Kulisch takes **152 ns at 64 elements** and **200 ns at 256**;
FP32_ARRIVAL takes 160 ns and 304 ns. Kulisch accumulation emits Kulisch values,
while FP32 accumulation emits FP32 values. Repeating the preload with 128 and
256 idle cycles gives the same measured latencies.

<figure id="fig-final-contribution" class="results-figure" markdown="span">

![Final-contribution latency for eight ranks, with 64- and 256-element vectors and an EPIC reference.](../../assets/images/evaluation/final_contribution_latency_8rank-en.svg){ loading=lazy }

<figcaption>RTL simulation. Eight ranks sharing one full-duplex port; 4 ns period.
The red EPIC Mode-II reference is approximately 230 ns. Its source does not
specify the vector length or the starting beat of the measurement.</figcaption>
</figure>

[EPIC's FPGA study](https://arxiv.org/html/2605.18683v2#appendix.K) reports that
reference for eight FP32 ranks on Agilex. The missing measurement details and
different platform limit it to contextual comparison.

## Line rate of the U280 profile

The [released build](resources.md) has one port, 280-bit Kulisch in four exact
banks, and no FP32 path. Its requirement is **at least 100 Gbit/s on every
input and output**, measured per stream from the first to the last accepted
beat. The test runs two ranks on one port with 4096 elements each, for all 24
pairs of four input formats and six output policies, and checks every value.

- DATA payload: **103.70 Gbit/s** for INT8, 102.08 for FP16/BF16, and **100.98**
  for FP32, which needs the most frames and pays about four admission cycles
  per frame.
- RESULT payload: **122.27 Gbit/s** for native and AUTO results, 121.26 for
  Kulisch, whatever the input format.
- AUTO with a few exact values among INT8 results, the hardest output case:
  **103.97–126.18 Gbit/s** of frame bytes over eight tiles. When every value of
  a tile fits one format, the tile leaves as one NumberGroup; a few exact values
  split it into several groups with their own headers, so fewer values leave
  per beat. The slowest, with
  exact values at lanes 16, 32 and 63, is the worst tile an exhaustive search
  found among tiles with up to four exact values.

A 100 GbE link carries at most 98.4 Gbit/s of frame bytes with 1514-byte
frames, so the core outpaces its port in every measured case.

<figure id="fig-u280-line-rate" class="results-figure" markdown="span">

![Sustained per-stream rates of the U280 profile against the 100 Gbit/s requirement.](../../assets/images/evaluation/u280_line_rate-en.svg){ loading=lazy }

<figcaption>RTL simulation. Slowest measured case of each stream: 4 ns period,
280-bit Kulisch, all 24 format pairs. DATA and RESULT count numeric payload; the
sparse AUTO bar counts AXI frame bytes of the worst of eight tiles.</figcaption>
</figure>

## On the U280 board

The same reductions ran on the simulated board top and on a real Alveo U280 at
CloudLab, with the stable 250 MHz bitstream. Two ranks of 4096 elements each
are reduced for eight format pairs; one host plays both ranks and reaches the
card through the 100G port of the cluster switch. The simulation drives the MAC
ports of `prism_u280_top` at the pace of a 100G MAC; the card runs each
reduction ten times, five on the host clock and five on the clock of the
host's network card. The same code checks and times both.

- **Results.** All 8 simulated and **all 80 board reductions are correct**.
- **RESULT rate.** At the simulated MAC every burst leaves at line rate. On the
  card the medians are **87–95 Gbit/s**, timed by the hardware clock of the
  host's ConnectX-5. Kulisch output, 128 frames per reduction, never drops below
  93 Gbit/s. Bursts with native or AUTO output sometimes pause once in the
  middle, for one to a few microseconds, which pulls single runs down to
  24–60 Gbit/s; the simulation does not show the pause, and its cause is
  still open.
- **Latency.** From the last DATA frame to the first RESULT frame the simulated
  card takes **0.7–0.8 µs** with Kulisch or AUTO output and **1.7 µs** with a
  native format. Seen from the host, the same interval
  is 11–17 µs: a CONTROL frame that the card answers in 0.12 µs needs
  9.3–9.8 µs to come back to the host, so most of the time is host stack and
  switch.
- **Input rate.** The host sends DATA from Python and cannot load the card, so
  the input rate on the card is not measured.

<figure id="fig-u280-board" class="results-figure" markdown="span">

![RESULT rate and last-DATA-to-first-RESULT time of eight format pairs, simulated board top against the U280 board.](../../assets/images/evaluation/u280_board-en.svg){ loading=lazy }

<figcaption>U280 board and simulated board top, same reductions: two ranks of
4096 elements, 250 MHz. Diamonds:
simulated board top, times at the MAC. Bars and dots: the board, medians and
single runs; rates on the NIC clock, times on the host clock. In brackets:
RESULT frames per reduction. Rates count frame bytes plus preamble, FCS and
gap, so the line rate is 100 Gbit/s; the simulated MAC moves 99 Gbit/s of beats
and has no gaps, which puts its values just above.</figcaption>
</figure>

??? info "Evidence sources"

    The figures are copied from the thesis evaluation assets. Throughput uses
    the Kulisch runs in
    `experiments/02-experiment-numbergroup-single/results/evaluation-cycle-exact.csv`.
    Response and final-contribution figures use the online-arrival runs under
    `build/experiments/fp32-arrival-online/`, with the latency source record in
    the thesis asset `final_contribution_latency_8rank_sources.json`.
    U280 profile rates come from the regression of commit `812a183`, suites
    `rtl-u280-profile` and `rtl-result-wide-target`; the values and the plotting
    script are in `experiments/05-experiment-u280-release/`.
    The board measurements, with the raw captures and the scripts that took
    and plotted them, are in `experiments/06-experiment-u280-board/`.

Line-rate input on the board and longer or multi-switch collectives require
[further measurements](../5-future-works/hardware.md).
