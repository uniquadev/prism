"""Simulated board top against the real card, one row per format pair."""

from __future__ import annotations

import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from .workload import PAIRS

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "STIXGeneral"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "prism",
    }
)

INK = "#202020"
BLUE = "#185D78"
PALE = "#9FBCCB"
# No dates or tool versions in the files, so a redraw gives the same bytes.
METADATA = {
    "pdf": {"Creator": None, "Producer": None, "CreationDate": None},
    "svg": {"Creator": None, "Date": None, "Format": None, "Type": None},
    "png": {"Software": None},
}
TEXT = {
    "en": {
        "rate": "RESULT rate (Gbit/s)",
        "latency": "Last DATA → first RESULT (µs)",
        "sim": "simulated board top, at the MAC",
        "board": "U280 board: median and runs",
        "line": "100 GbE",
    },
    "it": {
        "rate": "Velocità RESULT (Gbit/s)",
        "latency": "Ultimo DATA → primo RESULT (µs)",
        "sim": "top della scheda simulato, al MAC",
        "board": "scheda U280: mediana ed esecuzioni",
        "line": "100 GbE",
    },
}


def values(samples: list[dict], pair: tuple[str, str], clock: str, key: str) -> list[float]:
    return [
        sample[key]
        for sample in samples
        if (sample["input_format"], sample["output_format"]) == pair
        and sample["clock"] == clock
        and sample[key] is not None
    ]


def label(pair: tuple[str, str], frames: int) -> str:
    output = "Kulisch" if pair[1] == "KULISCH" else pair[1]
    return f"{pair[0]} → {output}  ({frames})"


def draw(sim: list[dict], board: list[dict], lang: str, output: Path) -> None:
    t = TEXT[lang]
    figure, (left, right) = plt.subplots(
        1,
        2,
        figsize=(6.6, 3.3),
        sharey=True,
        gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.14},
    )
    rows = list(range(len(PAIRS)))[::-1]
    names = []
    for y, pair in zip(rows, PAIRS, strict=True):
        names.append(label(pair, int(values(sim, pair, "mac", "result_frames")[0])))
        measured = (
            (
                left,
                values(board, pair, "nic", "result_rate_gbps"),
                values(sim, pair, "mac", "result_rate_gbps"),
                1.0,
            ),
            (
                right,
                values(board, pair, "host", "final_latency_ns"),
                values(sim, pair, "mac", "final_latency_ns"),
                1e-3,
            ),
        )
        for axis, on_board, simulated, scale in measured:
            axis.scatter(
                [v * scale for v in on_board],
                [y - 0.13] * len(on_board),
                s=12,
                color=PALE,
                lw=0,
                zorder=2,
            )
            middle = statistics.median(on_board) * scale
            axis.plot([middle, middle], [y - 0.42, y + 0.16], color=BLUE, lw=2.2, zorder=3)
            axis.scatter(
                [statistics.median(simulated) * scale],
                [y + 0.22],
                s=26,
                marker="D",
                facecolor="white",
                edgecolor=INK,
                lw=1.0,
                zorder=4,
            )
    left.axvline(100, color=INK, ls="--", lw=1.0, zorder=1)
    left.text(101.5, -0.55, t["line"], fontsize=9, color=INK, va="center")
    left.set(xlim=(0, 110), ylim=(-0.8, len(PAIRS) - 0.4))
    right.set_xlim(left=0)
    left.set_yticks(rows, names, fontsize=10)
    left.set_xlabel(t["rate"], fontsize=9.5)
    right.set_xlabel(t["latency"], fontsize=9.5)
    for axis in (left, right):
        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)
        axis.tick_params(axis="y", length=0)
        axis.tick_params(axis="x", labelsize=9)
        if lang == "it":
            axis.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    handles = [
        Line2D(
            [],
            [],
            marker="D",
            ls="none",
            markerfacecolor="white",
            markeredgecolor=INK,
            label=t["sim"],
        ),
        Line2D(
            [],
            [],
            color=BLUE,
            lw=2.2,
            marker="o",
            markerfacecolor=PALE,
            markeredgecolor=PALE,
            markersize=4,
            label=t["board"],
        ),
    ]
    figure.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.55, 1.04),
        ncol=2,
        fontsize=9,
        frameon=False,
        handlelength=1.6,
    )
    for ext in ("pdf", "svg", "png"):
        figure.savefig(
            output / f"u280_board-{lang}.{ext}",
            dpi=220,
            facecolor="white",
            bbox_inches="tight",
            pad_inches=0.04,
            metadata=METADATA[ext],
        )
    plt.close(figure)


def median(samples: list[dict], pair: tuple[str, str], clock: str, key: str) -> float:
    found = values(samples, pair, clock, key)
    return statistics.median(found) if found else float("nan")


def score(samples: list[dict], pair: tuple[str, str]) -> str:
    runs = [s for s in samples if (s["input_format"], s["output_format"]) == pair]
    return f"{sum(s['correct'] for s in runs)}/{len(runs)}"


def table(sim: list[dict], board: list[dict]) -> str:
    """Medians; sim at the MAC, board RESULT rate on the NIC clock, times on the host clock."""
    lines = [
        "| Input → output | RESULT frames | Correct sim, board "
        "| RESULT rate sim / board (Gbit/s) | Last DATA → first RESULT sim / board (µs) "
        "| CONTROL round trip sim / board (µs) |",
        "| --- | ---: | :---: | ---: | ---: | ---: |",
    ]
    for pair in PAIRS:
        rate = (
            median(sim, pair, "mac", "result_rate_gbps"),
            median(board, pair, "nic", "result_rate_gbps"),
        )
        latency = (
            median(sim, pair, "mac", "final_latency_ns") / 1e3,
            median(board, pair, "host", "final_latency_ns") / 1e3,
        )
        trip = (
            median(sim, pair, "mac", "control_round_trip_min_ns") / 1e3,
            median(board, pair, "host", "control_round_trip_min_ns") / 1e3,
        )
        lines.append(
            f"| {pair[0]} → {pair[1]} | {int(median(sim, pair, 'mac', 'result_frames'))} "
            f"| {score(sim, pair)}, {score(board, pair)} "
            f"| {rate[0]:.1f} / {rate[1]:.1f} | {latency[0]:.2f} / {latency[1]:.2f} "
            f"| {trip[0]:.2f} / {trip[1]:.2f} |"
        )
    return "\n".join(lines)


def plot(
    sim_run: tuple[dict, list[dict]], board_run: tuple[dict, list[dict]], output: Path
) -> None:
    (sim_manifest, sim), (board_manifest, board) = sim_run, board_run
    if sim_manifest["backend"] != "sim" or board_manifest["backend"] != "board":
        raise ValueError("plot takes a sim run and a board run")
    output.mkdir(parents=True, exist_ok=True)
    for lang in ("en", "it"):
        draw(sim, board, lang, output)
    text = table(sim, board)
    (output / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(f"Figures and summary: {output}")
