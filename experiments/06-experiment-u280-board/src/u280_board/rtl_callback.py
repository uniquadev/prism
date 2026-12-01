"""Cocotb callback: the reductions on the simulated board top, timed at its MAC ports.

``prism_u280_top`` is simulated as the rtl-u280-board suite does: the MAC of
the OpenNIC shell is replaced by stream ports in its clock, and everything
from there to the core is the design of the bitstream. Both ports run at a
MAC's pace: three beats of 64 bytes in five cycles of 322 MHz, 99 Gbit/s.
A frame is timed at its last beat, in simulated nanoseconds.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ReadOnly, RisingEdge, Timer
from cocotb.utils import get_sim_time
from prism_ccl.application.single import run_single
from prism_ccl.board import U280
from prism_ccl.domain.model import OperationKey
from prism_ccl.wire.data import PacketClass
from prism_experiments.artifacts import write_json

from .timing import Frame, summary
from .workload import PAIRS, correct, operation

PATTERN = (1, 1, 1, 0, 0)
TIMEOUT_CYCLES = 20_000
NODE = bytes(U280.node)


class MacPorts:
    """Frames of the manager and the ranks through the MAC ports, with their times."""

    def __init__(self, dut: Any) -> None:
        self.dut = dut
        self.clock = dut.cmac_port[0].cmac_subsystem_inst.cmac_clk
        self.pending: list[bytes] = []
        self.frames: list[Frame] = []
        self.rx_phase = 0
        self._tasks: list[Any] = []

    def start(self) -> None:
        self._tasks = [cocotb.start_soon(self._ready()), cocotb.start_soon(self._capture())]

    def stop(self) -> None:
        for task in self._tasks:
            task.cancel()

    def _record(self, frame: bytes, to_node: bool) -> None:
        self.frames.append(Frame(get_sim_time("ns"), to_node, len(frame), frame[15]))

    async def _ready(self) -> None:
        phase = 0
        while True:
            self.dut.sim_tx_tready.value = PATTERN[phase]
            phase = (phase + 1) % len(PATTERN)
            await RisingEdge(self.clock)

    async def _capture(self) -> None:
        dut, frame = self.dut, bytearray()
        while True:
            await RisingEdge(self.clock)
            await ReadOnly()
            if not (int(dut.sim_tx_tvalid.value) and int(dut.sim_tx_tready.value)):
                continue
            keep = int(dut.sim_tx_tkeep.value)
            frame.extend(int(dut.sim_tx_tdata.value).to_bytes(64, "little")[: keep.bit_count()])
            if int(dut.sim_tx_tlast.value):
                self.pending.append(bytes(frame))
                if frame[6:12] == NODE:
                    self._record(frame, to_node=False)
                frame.clear()

    async def send(self, port: int, frame: bytes) -> None:
        assert port == 0
        dut = self.dut
        for offset in range(0, len(frame), 64):
            while not PATTERN[self.rx_phase]:
                dut.sim_rx_tvalid.value = 0
                self.rx_phase = (self.rx_phase + 1) % len(PATTERN)
                await RisingEdge(self.clock)
            beat = frame[offset : offset + 64]
            dut.sim_rx_tdata.value = int.from_bytes(beat.ljust(64, b"\0"), "little")
            dut.sim_rx_tkeep.value = (1 << len(beat)) - 1
            dut.sim_rx_tlast.value = int(offset + 64 >= len(frame))
            dut.sim_rx_tvalid.value = 1
            self.rx_phase = (self.rx_phase + 1) % len(PATTERN)
            await RisingEdge(self.clock)
        dut.sim_rx_tvalid.value = 0
        self._record(frame, to_node=True)

    async def receive(
        self, packet_class: PacketClass, *, port: int, destination_mac: bytes | None = None
    ) -> bytes:
        for _ in range(TIMEOUT_CYCLES):
            for index, frame in enumerate(self.pending):
                if frame[15] == packet_class and (
                    destination_mac is None or frame[:6] == destination_mac
                ):
                    return self.pending.pop(index)
            await RisingEdge(self.clock)
        raise TimeoutError(f"the board sent no {packet_class.name} frame on port {port}")


async def boot(dut: Any) -> None:
    """Power on: the MMCM locks, the shell and the core leave reset, the MAC is set up."""
    dut.sysclk_n.value = 0
    for name in (
        "sim_rx_tvalid",
        "sim_rx_tdata",
        "sim_rx_tkeep",
        "sim_rx_tlast",
        "sim_rx_tuser_err",
    ):
        getattr(dut, name).value = 0
    dut.sim_tx_tready.value = 1
    cocotb.start_soon(Clock(dut.sysclk_p, 10, unit="ns").start())
    for _ in range(200):
        await Timer(1, unit="us")
        if int(dut.core_rst_n.value) and int(dut.cmac_rst_done.value):
            break
    else:
        raise AssertionError("the board did not leave its reset within 200 us")
    await Timer(20, unit="us")


@cocotb.test()
async def measure_board_top(dut: Any) -> None:
    run_dir = Path(os.environ["PRISM_EXPERIMENT_RUN"])
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    await boot(dut)
    samples, number = [], 0
    for pair in PAIRS:
        for repetition in range(manifest["repetitions"]):
            number += 1
            scenario, binding, expected = operation(
                pair, OperationKey(job_id=1, group_id=1, operation_id=number)
            )
            ports = MacPorts(dut)
            ports.start()
            try:
                outcome = await run_single(scenario, binding, ports)
                await Timer(5, unit="us")
            finally:
                ports.stop()
            sample = {
                "input_format": pair[0],
                "output_format": pair[1],
                "repetition": repetition,
                "clock": "mac",
                "correct": correct(pair, outcome, expected),
                **summary(ports.frames),
            }
            samples.append(sample)
            dut._log.info("%s->%s: %s", *pair, sample)
            assert sample["correct"], f"{pair}: wrong result"
    write_json(run_dir / "samples.json", samples)
