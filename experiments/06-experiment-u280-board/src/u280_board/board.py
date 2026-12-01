"""Board backend: the reductions on a real card, timed from packet captures.

The host reaches port 0 of the card through ``interface`` and plays the
manager and both ranks over raw Ethernet, as ``prism-single`` does. Each
reduction runs twice, once in each of two capture passes:

- ``host``: tcpdump stamps sent and received frames with the kernel clock, so
  latencies between them can be taken; they include the host stack and the switch.
- ``nic``: tcpdump takes the hardware stamp of the network card
  (``-j adapter_unsynced``), for received frames only; it times the RESULT burst
  as the card puts it on the wire.

Needs Linux, root (raw sockets and tcpdump) and a network card with hardware
receive stamps.
"""

from __future__ import annotations

import asyncio
import os
import signal
import struct
import subprocess
import time
from pathlib import Path

from prism_ccl.application.single import run_single
from prism_ccl.board import U280
from prism_ccl.domain.model import OperationKey
from prism_ccl.transport.raw import RawEthernetTransport

from .timing import Frame, split_operations, summary
from .workload import PAIRS, correct, operation

# Runs are a second apart; frames of one run are never this far apart.
GAP_NS = 300e6
PAUSE_S = 1.0


def read_pcap(path: Path, node: bytes, received_only: bool) -> list[Frame]:
    frames = []
    with path.open("rb") as capture:
        header = capture.read(24)
        if struct.unpack("<I", header[:4])[0] != 0xA1B23C4D:
            raise ValueError(f"{path}: not a nanosecond pcap")
        while len(record := capture.read(16)) == 16:
            seconds, nanoseconds, included, original = struct.unpack("<IIII", record)
            data = capture.read(included)
            if len(data) < 16 or data[12:14] != b"\x88\xb5":
                continue
            to_node, from_node = data[0:6] == node, data[6:12] == node
            if not (to_node or from_node) or (received_only and to_node):
                continue
            frames.append(Frame(seconds * 1_000_000_000 + nanoseconds, to_node, original, data[15]))
    return frames


def capture_pass(
    interface: str, clock: str, repetitions: int, run_dir: Path, timeout_s: float
) -> list[dict]:
    pcap = run_dir / f"{clock}.pcap"
    command = [
        "tcpdump",
        "-i",
        interface,
        "-nn",
        "-s",
        "128",
        "-B",
        "65536",
        "--time-stamp-precision",
        "nano",
        "-w",
        str(pcap),
    ]
    if clock == "nic":
        command += ["-j", "adapter_unsynced"]
    tcpdump = subprocess.Popen(
        [*command, "ether", "proto", "0x88b5"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(2)
    runs = []
    try:
        for pair in PAIRS:
            for repetition in range(repetitions):
                # Each run is a job of its own, so the node never takes it for one it has seen.
                key = OperationKey(job_id=time.time_ns(), group_id=1, operation_id=1)
                scenario, binding, expected = operation(pair, key)
                started = time.monotonic()
                with RawEthernetTransport({0: interface}, timeout_s=timeout_s) as transport:
                    outcome = asyncio.run(run_single(scenario, binding, transport))
                runs.append(
                    {
                        "input_format": pair[0],
                        "output_format": pair[1],
                        "repetition": repetition,
                        "clock": clock,
                        "correct": correct(pair, outcome, expected),
                        "host_seconds": time.monotonic() - started,
                    }
                )
                print(
                    f"{clock} {pair[0]}->{pair[1]} #{repetition}: "
                    f"{'correct' if runs[-1]['correct'] else 'WRONG'}",
                    flush=True,
                )
                time.sleep(PAUSE_S)
    finally:
        time.sleep(1)
        tcpdump.send_signal(signal.SIGINT)
        tcpdump.wait(timeout=30)
    operations = split_operations(
        read_pcap(pcap, bytes(U280.node), received_only=clock == "nic"), GAP_NS
    )
    if len(operations) != len(runs):
        raise RuntimeError(f"{clock} capture holds {len(operations)} operations, ran {len(runs)}")
    for run, frames in zip(runs, operations, strict=True):
        run.update(summary(frames))
    return runs


def collect(interface: str, repetitions: int, run_dir: Path, timeout_s: float = 5.0) -> list[dict]:
    if os.geteuid() != 0:
        raise RuntimeError("the board backend needs root for raw sockets and tcpdump")
    samples = []
    for clock in ("host", "nic"):
        samples += capture_pass(interface, clock, repetitions, run_dir, timeout_s)
    return samples
