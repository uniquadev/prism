# U280 board: simulation and card

The same reductions run on the simulated board top and on a real Alveo U280,
and the same code measures both. Used in
[4.1 Performance](../../docs/chapters/4-results/performance.md#on-the-u280-board).

## Workload

Two ranks of 4096 elements each are reduced to rank 1 by the one-port U280
build (280-bit Kulisch), for eight input/output format pairs. The reduction is
the one of `prism-single` and of the `rtl-u280-board` suite
(`prism_ccl.cli.single_run.reduction`); every result is checked against the
exact sum, and native outputs also bit for bit.

## Backends

- `sim`: `prism_u280_top` in Verilator, with the sources of the
  `rtl-u280-board` suite: the MAC is replaced by stream ports in its clock, and
  everything from there to the core is the design of the bitstream. Both ports
  run at the pace of a 100G MAC, three beats of 64 bytes in five cycles of
  322 MHz (99 Gbit/s). Frames are timed at their last beat at the MAC.
- `board`: a host reaches port 0 of the card through a switch and plays the
  manager and both ranks over raw Ethernet. Every reduction runs once in each
  of two tcpdump passes: `host` stamps sent and received frames with the
  kernel clock (latencies, which include the host stack and the switch), and
  `nic` takes the hardware receive stamp of the host's network card (the
  RESULT rate as the card puts frames on the wire).

`timing.py` computes the metrics of both from the frame records:

- RESULT rate: wire bytes of every RESULT frame after the first (frame plus
  24 bytes of preamble, FCS and gap) over the time from the first to the last,
  so 100 Gbit/s is the line rate;
- last DATA frame to the node → first RESULT frame from it;
- shortest CONTROL round trip.

## Run

Simulation, from the PRISM root (Linux or the Docker image with Verilator):

```sh
uv run --python 3.13 experiments/run/launch.py run 06-experiment-u280-board -- collect --backend sim --repetitions 1
```

Board, on the host cabled to the card, as root, with the bitstream loaded
([2.3 Alveo U280](../../docs/chapters/2-getting-started/u280.md)):

```sh
sudo python experiments/06-experiment-u280-board/experiment.py collect --backend board \
    --interface <100G interface> --repetitions 5 --bitstream-sha256 <sha256 of the .bit>
```

The simulation is deterministic, so one repetition is enough. Then compare the
two runs:

```sh
uv run --python 3.13 experiments/run/launch.py run 06-experiment-u280-board -- plot \
    --sim experiments/06-experiment-u280-board/results/sim \
    --board experiments/06-experiment-u280-board/results/board
```

## Results

`results/sim` and `results/board` hold the runs used in the documentation:
manifests, samples and, for the board, both captures. The board run took
place on 1 December 2026 on CloudLab (OCT cluster, node `pc160`), with the
v1.1.0 bitstream (SHA-256
`9c9340bfc08f3291baea2e91eef3832f3ec638a8f27ed878f1d2b525515b17b7`).
`results/summary.md` holds the medians, and `results/u280_board-{en,it}` the
figure.

## Limits

- Board latencies use the host clock and include the host stack and two
  passes through the switch; the simulated ones are taken at the card's MAC.
- The host sends DATA from Python and cannot load the card, so the input rate
  on the card is not measured.
- Bursts of three or six frames give only two to five gaps, so single board
  rates are noisy.
- On the card, bursts with native or AUTO output sometimes pause once for one
  to a few microseconds; Kulisch output and the simulation do not. The cause is
  still open.
- The simulated MAC moves 99 Gbit/s of beats with no gaps between frames, so
  its rates, which count the wire overhead, land just above 100 Gbit/s.
