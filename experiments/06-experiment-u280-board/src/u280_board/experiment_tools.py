"""Run the U280 reductions on the simulated board top or on a real card, and compare them."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from prism_experiments.artifacts import new_run, repository_root, source_identity, write_json

from .workload import ELEMENTS, PAIRS

HERE = Path(__file__).resolve().parents[2]
ROOT = repository_root(HERE)
HDL = ROOT / "repo/prism-hdl"
SHELL = Path(ROOT / "build/cache/open-nic-shell")


def board_sources() -> tuple[tuple[Path, ...], tuple[str, ...]]:
    """The sources and Verilator options of the rtl-u280-board suite."""
    import sys

    from prism_experiments.rtl import read_manifest

    sys.path.insert(0, str(HDL / "integrations"))
    from build_support import prepare_open_nic

    prepare_open_nic(SHELL)
    shell = SHELL / "src"
    board = HDL / "integrations/u280"
    sources = (
        *read_manifest(HDL),
        *read_manifest(HDL, "verification/rtl.f"),
        board / "sim/xilinx_models.sv",
        board / "sim/cmac_subsystem_axi_crossbar.sv",
        *(
            shell / name
            for name in (
                "utility/generic_reset.sv",
                "utility/axi_lite_register.sv",
                "utility/axi_lite_slave.sv",
                "utility/axi_stream_register_slice.sv",
                "utility/axi_stream_packet_fifo.sv",
                "utility/axi_stream_packet_buffer.sv",
                "utility/axi_stream_size_counter.sv",
                "utility/level_trigger_cdc.sv",
                "cmac_subsystem/cmac_subsystem_address_map.v",
                "cmac_subsystem/cmac_subsystem.sv",
                "packet_adapter/packet_adapter_register.v",
                "packet_adapter/packet_adapter_rx.sv",
                "packet_adapter/packet_adapter_tx.sv",
                "packet_adapter/packet_adapter.sv",
            )
        ),
        *sorted((board / "rtl").glob("*.sv")),
    )
    return sources, ("+define+__au280__", f"-I{shell}", "--timescale", "1ns/1ps")


def collect(args: argparse.Namespace) -> Path:
    run_dir = new_run(ROOT, f"{HERE.name}/{args.backend}", args.output)
    manifest = {
        "schema_version": 1,
        "status": "running",
        "experiment": HERE.name,
        "backend": args.backend,
        "elements_per_rank": ELEMENTS,
        "pairs": [list(pair) for pair in PAIRS],
        "repetitions": args.repetitions,
        "provenance": source_identity(ROOT, HERE),
    }
    if args.backend == "board":
        manifest |= {
            "interface": args.interface,
            "bitstream_sha256": args.bitstream_sha256,
            "measurement_points": {
                "host": "kernel clock of the host, frames sent and received",
                "nic": "hardware receive stamp of the host's network card",
            },
        }
    else:
        manifest["measurement_points"] = {
            "mac": "the MAC stream ports of prism_u280_top, at the last beat of each frame"
        }
    write_json(run_dir / "manifest.json", manifest)
    try:
        if args.backend == "board":
            from .board import collect as collect_board

            samples = collect_board(args.interface, args.repetitions, run_dir)
            write_json(run_dir / "samples.json", samples)
        else:
            from prism_experiments.rtl import RtlDevice, run_cocotb

            sources, options = board_sources()
            run_cocotb(
                RtlDevice("prism_u280_top", sources, build_args=options),
                root=ROOT,
                experiment=HERE,
                module="src.u280_board.rtl_callback",
                run_dir=run_dir,
            )
        manifest["status"] = "complete"
    except BaseException as error:
        manifest["status"] = "failed"
        manifest["error"] = repr(error)
        raise
    finally:
        write_json(run_dir / "manifest.json", manifest)
    print(f"Measurements: {run_dir}")
    return run_dir


def load(run_dir: Path) -> tuple[dict, list[dict]]:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise ValueError(f"{run_dir} is not a complete run")
    return manifest, json.loads((run_dir / "samples.json").read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("collect")
    command.add_argument("--backend", choices=("sim", "board"), required=True)
    command.add_argument("--interface", help="board: host interface that reaches port 0")
    command.add_argument("--repetitions", type=int, default=5)
    command.add_argument("--bitstream-sha256", help="board: SHA-256 of the loaded bitstream")
    command.add_argument("--output", type=Path)
    command = commands.add_parser("plot")
    command.add_argument("--sim", type=Path, required=True)
    command.add_argument("--board", type=Path, required=True)
    command.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    try:
        if args.command == "collect":
            if args.backend == "board" and not args.interface:
                raise ValueError("the board backend needs --interface")
            if args.repetitions < 1:
                raise ValueError("at least one repetition")
            collect(args)
        else:
            from .plot import plot

            plot(load(args.sim), load(args.board), args.output)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f"error: {error}\n")
