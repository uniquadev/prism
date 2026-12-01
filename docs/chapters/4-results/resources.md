---
description: "Timing, placement, utilization and power of the PRISM Alveo U280 build at 250 MHz."
---

# 4.3 Implementation

The figures come from the **Vivado 2022.1 post-route** implementation of the
U280 board build of the v1.1.0 release (`make u280 RS_FEC=off`): the SINGLE core with **one port and
four 280-bit Kulisch banks**, without the FP32 arrival path, behind the CMAC
subsystem and packet adapter of the OpenNIC shell
(see [`prism_u280_top`](../3-architecture/4-modules/components/prism_u280_top.md)).

## Timing

Every path meets the 4 ns period of the 250 MHz clock: worst setup slack
**+0.042 ns**, worst hold slack +0.003 ns, and no failing endpoint among 1.27
million. The design was routed against a period 0.060 ns shorter than 4 ns, to
keep some margin. Its bitstream is attached to the v1.1.0 release and
[runs on a real card](performance.md#on-the-u280-board).

## Placement

The U280 is built from three dies, or super logic regions (SLRs). The design
fills SLR1 and SLR2; SLR0, next to the HBM, stays empty. The output path, which
classifies results, forms the AUTO groups, and writes RESULT frames, covers
most of both dies. Signals between SLR1 and SLR2 use 13,939 of the 23,040
links across that boundary (61%).

<figure id="fig-u280-placement" class="results-figure" markdown="span">

![Vivado device view of the placed U280 build, coloured by block.](../../assets/images/evaluation/u280_placement-en.svg){ loading=lazy }

<figcaption>Routed v1.0.0 checkpoint in the Vivado device view; v1.1.0 keeps
its floorplan. SLR2 is at the top; the CMAC drives QSFP0 from the left edge of
SLR2; SLR0 is unused.</figcaption>
</figure>

## Utilization

| Resource | Board build | Core | Device | SLR1 | SLR2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| CLB LUTs | 527,764 | 517,780 | **40.48%** | 64.96% | 57.21% |
| CLB registers | 544,014 | 510,278 | 20.86% | 39.36% | 23.61% |
| BRAM tiles | 281 | 263.5 | 13.94% | 39.36% | 2.46% |
| DSPs | 6 | 6 | 0.07% | 0.20% | 0.00% |

The output path uses 68% of the LUTs, the exact arithmetic (banks and final
rounding) 26%, reception and control 4%, and the CMAC subsystem with the packet
adapter about 10,000 LUTs, or 2%.

## Power

Vivado's vectorless estimate of on-chip power is **13.5 W**: 10.0 W dynamic and
3.4 W static, at a junction temperature of 30.9 °C. The core accounts for
6.5 W and the 100G port for 3.4 W, 2.3 W of which go to its four 25 Gbit/s
transceivers. Clock distribution alone costs 3.8 W, more than the CLB logic
(0.8 W).

<figure id="fig-u280-budget" class="results-figure" markdown="span">

![Share of LUTs by block and of estimated on-chip power by component.](../../assets/images/evaluation/u280_budget-en.svg){ loading=lazy }

<figcaption>LUT shares by block of the board build, and Vivado's vectorless
power estimate at 25 °C ambient.</figcaption>
</figure>

## Scope and limits

- These figures describe the board build; the
  [two-port performance simulations](performance.md) use a different
  configuration, and the [line rate of this profile](performance.md#line-rate-of-the-u280-profile)
  is measured separately. The 280-bit arithmetic-bank width also differs from
  the 320-bit serialized Kulisch representation used in the
  [traffic comparison](traffic.md).
- Timing closes with little margin: a small change of the design or of the
  flow can leave a full build short of it (see [Alveo U280](../2-getting-started/u280.md)).
- Two ports pass the same rate tests in simulation, but need 687,220 LUTs
  after synthesis, and their readout crosses the SLR boundaries more often
  than the 23,040 links allow. The readout has to change before two ports can
  be placed.
- An area comparison with an equivalent FP32 profile is still missing.
- The thesis as deposited reports an earlier revision of the standalone core,
  at 682,704 LUTs (52.37%).

Rates and latencies on the card are in [4.1 Performance](performance.md#on-the-u280-board);
power on the card is part of the [hardware work](../5-future-works/hardware.md).

??? info "Report provenance"

    `utilization.rpt` and `timing_summary.rpt` of the build that produced the
    v1.1.0 bitstream, dated 25 November 2026; hierarchical utilization, use per
    SLR and power from `report_utilization` and `report_power` on its routed
    checkpoint. The numbers, the Vivado screenshot and the plotting script are
    in `experiments/05-experiment-u280-release/`.

    Bitstream SHA-256:
    `9c9340bfc08f3291baea2e91eef3832f3ec638a8f27ed878f1d2b525515b17b7`.
