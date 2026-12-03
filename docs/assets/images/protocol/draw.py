"""Draw the storyboards of the protocol page as SVG.

    python docs/assets/images/protocol/draw.py

Writes single-node-lifecycle/*.svg and reduce-lifecycle/*.svg next to this
script. Every frame uses the same icons and the same arrow code:

- host runtime (not a PRISM frame): grey;
- CONTROL request: blue, solid; its ACK: green, dashed;
- DATA: orange, solid; RESULT: green, solid;
- PROGRESS, the feedback on one DATA or RESULT transfer: violet, dashed.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent

INK = "#1f1f1f"
DIM = 0.28
LINK = "#a0a0a0"
FONT = "Helvetica, Arial, sans-serif"
COLOURS = {
    "runtime": "#5f6368",
    "control": "#1a56db",
    "ack": "#16a34a",
    "data": "#ea6a12",
    "result": "#16a34a",
    "progress": "#7c3aed",
}
DASHED = {"ack", "progress"}
LEGEND = {
    "runtime": "host runtime",
    "control": "CONTROL",
    "ack": "CONTROL ACK",
    "data": "DATA",
    "result": "RESULT",
    "progress": "PROGRESS",
}

# Output language: "en" (default) or "it". Italian files get a -it.svg suffix.
LANG = os.environ.get("PRISM_LANG", "en")
# Italian text of the labels; protocol names (CONTROL, STAGE, rank0...) stay as they are.
TEXT_IT = {
    "host runtime": "runtime dell'host",
    "CONTROL ACK": "ACK CONTROL",
    "ARRIVE": "ARRIVO",
    "ACTIVE": "ATTIVO",
    "waits for both ranks": "attende entrambi i rank",
    "waits for all four ranks": "attende tutti e quattro i rank",
    "DATA from rank0": "DATA da rank0",
    "DATA from rank1": "DATA da rank1",
    "same range i": "stesso intervallo i",
    "range i": "intervallo i",
    "context freed": "contesto liberato",
    "context still installed": "contesto ancora installato",
    "generation kept": "generation conservata",
    "local context": "contesto locale",
    "own bindings only": "solo binding propri",
    "for L0": "per L0",
    "for L1": "per L1",
    "RESULT, path A": "RESULT, percorso A",
    "RESULT, path B": "RESULT, percorso B",
    "COMPLETE from S0, L0, L1": "COMPLETE da S0, L0, L1",
}

Point = tuple[float, float]
# Space between an arrow and the box it leaves or reaches; corner radius of routes.
MARGIN = 12
RADIUS = 16


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_width(text: str, size: float) -> float:
    return len(text) * size * 0.56


@dataclass
class Frame:
    width: int
    height: int
    parts: list[str] = field(default_factory=list)
    used: list[str] = field(default_factory=list)

    def add(self, svg: str) -> None:
        self.parts.append(svg)

    # ---- icons -----------------------------------------------------------

    def am(self, x: float, y: float, *, dim: bool = False) -> None:
        """The Aggregation Manager: a box with a gear, centred on (x, y)."""
        teeth, outer, inner = 8, 24, 18
        points = []
        for i in range(teeth * 4):
            angle = math.pi * 2 * i / (teeth * 4)
            radius = outer if i % 4 in (1, 2) else inner
            points.append(
                f"{x + radius * math.cos(angle):.1f},{y + 22 + radius * math.sin(angle):.1f}"
            )
        blue = COLOURS["control"]
        self.add(
            f'<g opacity="{DIM if dim else 1}">'
            f'<rect x="{x - 75}" y="{y - 70}" width="150" height="140" rx="12" fill="#fff" '
            f'stroke="{INK}" stroke-width="3"/>'
            f'<text x="{x}" y="{y - 22}" font-size="34" font-weight="700" text-anchor="middle" '
            f'fill="{INK}">AM</text>'
            f'<polygon points="{" ".join(points)}" fill="none" stroke="{blue}" '
            f'stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="{x}" cy="{y + 22}" r="8" fill="none" stroke="{blue}" '
            f'stroke-width="2.5"/></g>'
        )

    def node(
        self, x: float, y: float, label: str, *, dim: bool = False, glow: str | None = None,
        tick: bool = False,
    ) -> None:
        """A switch running PRISM, centred on (x, y), with its name above."""
        w, h = 230, 80
        ports = "".join(
            f'<rect x="{x - 92 + col * 26}" y="{y - 24 + row * 26}" width="17" height="15" '
            f'rx="2" fill="{INK}"/>'
            for row in range(2)
            for col in range(6)
        )
        halo = (
            f'<rect x="{x - w / 2 - 5}" y="{y - h / 2 - 5}" width="{w + 10}" height="{h + 10}" '
            f'rx="12" fill="none" stroke="{glow}" stroke-width="5" opacity="0.75"/>'
            if glow
            else ""
        )
        right = x + text_width(label, 30) / 2 + 14
        check = (
            f'<path d="M{right} {y - 68} l9 10 l17 -22" fill="none" stroke="{COLOURS["ack"]}" '
            f'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
            if tick
            else ""
        )
        blue = COLOURS["control"]
        self.add(
            f'<g opacity="{DIM if dim else 1}">{halo}'
            f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="9" fill="#fff" '
            f'stroke="{INK}" stroke-width="3"/>{ports}'
            f'<rect x="{x + 75}" y="{y - 13}" width="20" height="5" rx="2.5" fill="{blue}"/>'
            f'<rect x="{x + 75}" y="{y + 6}" width="20" height="5" rx="2.5" fill="{blue}"/>'
            f'<text x="{x}" y="{y - 56}" font-size="30" font-weight="700" text-anchor="middle" '
            f'fill="{INK}">{esc(label)}</text>{check}</g>'
        )

    def card(
        self, x: float, y: float, label: str, *, dim: bool = False, glow: str | None = None
    ) -> None:
        """A host network card (one rank), centred on (x, y), with its name below."""
        w, h = 180, 92
        left, top = x - w / 2, y - h / 2
        edge = glow or INK
        pins = "".join(
            f'<line x1="{left + 40 + i * 7}" y1="{top + 16}" x2="{left + 40 + i * 7}" '
            f'y2="{top + 10}" stroke="{INK}" stroke-width="1.5"/>'
            f'<line x1="{left + 40 + i * 7}" y1="{top + 64}" x2="{left + 40 + i * 7}" '
            f'y2="{top + 70}" stroke="{INK}" stroke-width="1.5"/>'
            for i in range(6)
        )
        lines = "".join(
            f'<line x1="{left + 112}" y1="{top + 26 + i * 12}" x2="{left + 160}" '
            f'y2="{top + 26 + i * 12}" stroke="{COLOURS["control"]}" stroke-width="3"/>'
            for i in range(4)
        )
        fingers = "".join(
            f'<line x1="{left + 62 + i * 8}" y1="{top + h}" x2="{left + 62 + i * 8}" '
            f'y2="{top + h + 12}" stroke="{INK}" stroke-width="1.5"/>'
            for i in range(9)
        )
        self.add(
            f'<g opacity="{DIM if dim else 1}">'
            f'<path d="M{left - 8} {top - 6} h8 v{h + 30}" fill="none" stroke="{edge}" '
            f'stroke-width="3"/>'
            f'<rect x="{left}" y="{top}" width="{w}" height="{h}" rx="4" fill="#fff" '
            f'stroke="{edge}" stroke-width="3"/>'
            f'<rect x="{left + 56}" y="{top + h}" width="76" height="14" rx="2" fill="#fff" '
            f'stroke="{edge}" stroke-width="2.5"/>{fingers}'
            f'<rect x="{left + 34}" y="{top + 16}" width="48" height="48" rx="4" fill="#fff" '
            f'stroke="{INK}" stroke-width="3"/>'
            f'<rect x="{left + 44}" y="{top + 26}" width="28" height="28" rx="2" fill="none" '
            f'stroke="{INK}" stroke-width="2"/>{pins}'
            f'<g transform="rotate(90 {left + 58} {top + 40})">{pins}</g>{lines}'
            f'<text x="{x}" y="{y + h / 2 + 50}" font-size="30" font-weight="600" '
            f'text-anchor="middle" fill="{INK}">{esc(label)}</text></g>'
        )

    def box(
        self, x: float, y: float, text: str, *, colour: str, sub: str | None = None,
        size: int = 20, dim: bool = False,
    ) -> None:
        """A rounded label box centred on (x, y)."""
        width = max(text_width(text, size), text_width(sub or "", size * 0.8)) + 32
        height = size * 1.9 + (size * 1.1 if sub else 0)
        left, top = x - width / 2, y - height / 2
        lines = (
            f'<text x="{x}" y="{top + size * 1.3:.1f}" font-size="{size}" text-anchor="middle" '
            f'fill="{colour}">{esc(text)}</text>'
        )
        if sub:
            lines += (
                f'<text x="{x}" y="{top + size * 2.4:.1f}" font-size="{size * 0.8:.0f}" '
                f'text-anchor="middle" fill="#666">{esc(sub)}</text>'
            )
        self.add(
            f'<g opacity="{DIM if dim else 1}"><rect x="{left:.1f}" y="{top:.1f}" '
            f'width="{width:.1f}" height="{height:.1f}" rx="8" fill="#fff" stroke="{colour}" '
            f'stroke-width="2.5"/>{lines}</g>'
        )

    def text(
        self, x: float, y: float, text: str, *, colour: str = INK, size: int = 23,
        anchor: str = "middle", weight: int = 400,
    ) -> None:
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{colour}" stroke="#fff" stroke-width="6" '
            f'paint-order="stroke" stroke-linejoin="round">{esc(text)}</text>'
        )

    def sigma(self, x: float, y: float, label: str) -> None:
        colour = COLOURS["data"]
        self.add(
            f'<circle cx="{x}" cy="{y}" r="24" fill="#fff" stroke="{colour}" stroke-width="3"/>'
            f'<text x="{x}" y="{y + 11}" font-size="32" font-weight="700" text-anchor="middle" '
            f'fill="{colour}">Σ</text>'
        )
        self.box(x, y + 56, label, colour=colour, size=22)

    # ---- routes ------------------------------------------------------------
    # A route is an orthogonal polyline. Links, arrows and wires all follow
    # routes, drawn with rounded corners like traces on a circuit board.

    def link(self, route: list[Point], *, dim: bool = False, dashed: bool = False) -> None:
        dash = ' stroke-dasharray="4 6"' if dashed else ""
        self.add(
            f'<path d="{rounded(route)}" fill="none" stroke="{LINK}" stroke-width="2"{dash} '
            f'opacity="{DIM if dim else 1}"/>'
        )

    def wire(self, kind: str, route: list[Point], *, start: float = 0) -> None:
        """A runtime path without a head (the shared part of a branching arrow)."""
        route = trim(route, start, 0)
        self.add(
            f'<path d="{rounded(route)}" fill="none" stroke="{COLOURS[kind]}" stroke-width="3"/>'
        )

    def arrow(
        self, kind: str, route: list[Point], label: str | None = None, *, shift: float = 0,
        side: float = 1, offset: float = 16, start: float = MARGIN, end: float = MARGIN,
        segment: int | None = None,
    ) -> None:
        """An arrow along ``route``, moved ``shift`` to its left; the label sits on ``side``
        of segment ``segment`` (the longest by default)."""
        colour = COLOURS[kind]
        if kind not in self.used:
            self.used.append(kind)
        path = trim(shifted(route, shift), start, end)
        dash = ' stroke-dasharray="10 7"' if kind in DASHED else ""
        self.add(
            f'<path d="{rounded(path)}" fill="none" stroke="{colour}" stroke-width="3"{dash} '
            f'marker-end="url(#head-{kind})"/>'
        )
        if not label:
            return
        pairs = list(zip(path, path[1:]))
        index = segment if segment is not None else max(
            range(len(pairs)), key=lambda k: math.dist(*pairs[k])
        )
        (ax, ay), (bx, by) = pairs[index]
        length = math.dist((ax, ay), (bx, by))
        ux, uy = (bx - ax) / length, (by - ay) / length
        nx, ny = uy, -ux
        mx = (ax + bx) / 2 + nx * offset * side
        my = (ay + by) / 2 + ny * offset * side
        if abs(ux) > abs(uy):  # horizontal segment: text above or below
            self.text(mx, my + (6 if ny * side < 0 else 20), label, colour=colour)
        else:  # vertical segment: text to the left or right
            anchor = "start" if nx * side > 0 else "end"
            self.text(mx, my + 7, label, colour=colour, anchor=anchor)

    def exchange(
        self, route: list[Point], forward: tuple[str, str | None],
        back: tuple[str, str | None], *, gap: float = 10, offset: float = 16,
        segment: int | None = None, back_segment: int | None = None,
    ) -> None:
        """A request along ``route`` and its reply back, one on each side of the link."""
        self.arrow(forward[0], route, forward[1], shift=gap, offset=offset, segment=segment)
        if back_segment is None and segment is not None:
            back_segment = len(route) - 2 - segment
        self.arrow(back[0], route[::-1], back[1], shift=gap, offset=offset, segment=back_segment)

    # ---- output ------------------------------------------------------------

    def save(self, path: Path) -> None:
        if LANG == "it":
            path = path.with_name(f"{path.stem}-it{path.suffix}")
        heads = "".join(
            f'<marker id="head-{kind}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" '
            f'fill="{colour}"/></marker>'
            for kind, colour in COLOURS.items()
        )
        legend, x, y = "", 40.0, self.height - 28
        for kind in self.used:
            dash = ' stroke-dasharray="10 7"' if kind in DASHED else ""
            legend += (
                f'<line x1="{x}" y1="{y}" x2="{x + 44}" y2="{y}" stroke="{COLOURS[kind]}" '
                f'stroke-width="3"{dash} marker-end="url(#head-{kind})"/>'
                f'<text x="{x + 56}" y="{y + 7}" font-size="21" fill="#444">{LEGEND[kind]}</text>'
            )
            x += 56 + text_width(LEGEND[kind], 21) + 36
        body = "".join(self.parts) + legend
        if LANG == "it":
            body = re.sub(r">([^<>]+)<",
                          lambda m: ">" + TEXT_IT.get(m.group(1), m.group(1)) + "<", body)
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" '
            f'font-family="{FONT}"><defs>{heads}</defs>'
            f'<rect width="{self.width}" height="{self.height}" fill="#fff"/>'
            + body + "</svg>\n",
            encoding="utf-8",
            newline="\n",
        )



def rounded(route: list[Point], radius: float = RADIUS) -> str:
    """SVG path through ``route`` with each corner rounded."""
    d = f"M{route[0][0]:.1f} {route[0][1]:.1f}"
    for prev, corner, nxt in zip(route, route[1:], route[2:]):
        r = min(radius, math.dist(prev, corner) / 2, math.dist(corner, nxt) / 2)
        a = _towards(corner, prev, r)
        b = _towards(corner, nxt, r)
        d += f" L{a[0]:.1f} {a[1]:.1f} Q{corner[0]:.1f} {corner[1]:.1f} {b[0]:.1f} {b[1]:.1f}"
    return d + f" L{route[-1][0]:.1f} {route[-1][1]:.1f}"


def _towards(origin: Point, target: Point, distance: float) -> Point:
    length = math.dist(origin, target) or 1
    return (
        origin[0] + (target[0] - origin[0]) * distance / length,
        origin[1] + (target[1] - origin[1]) * distance / length,
    )


def shifted(route: list[Point], d: float) -> list[Point]:
    """The route moved ``d`` to the left of its direction of travel (orthogonal routes)."""
    if not d:
        return list(route)
    normals = []
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        length = math.dist((ax, ay), (bx, by))
        normals.append(((by - ay) / length, -(bx - ax) / length))
    out = []
    for i, (x, y) in enumerate(route):
        near = [normals[k] for k in (i - 1, i) if 0 <= k < len(normals)]
        nx = sum(n[0] for n in near)
        ny = sum(n[1] for n in near)
        if len(near) == 2 and abs(near[0][0] * near[1][0] + near[0][1] * near[1][1]) > 0.99:
            nx, ny = near[0]  # straight through: no corner
        out.append((x + nx * d, y + ny * d))
    return out


def trim(route: list[Point], start: float, end: float) -> list[Point]:
    """The route without ``start`` at its beginning and ``end`` at its end."""
    route = list(route)
    if start:
        route[0] = _towards(route[0], route[1], start)
    if end:
        route[-1] = _towards(route[-1], route[-2], end)
    return route


# ---------------------------------------------------------------------------
# One SINGLE node: AM top left, SINGLE in the middle, two ranks below.

SW, SH = 1200, 760
AM1 = (170, 150)
SINGLE = (650, 300)
RANKS1 = ((390, 570), (910, 570))
# The switch spans 535-765 x 260-340; a card's top edge is 46 above its centre.
S_R = (
    [(600, 340), (600, 430), (390, 430), (390, 524)],
    [(700, 340), (700, 430), (910, 430), (910, 524)],
)
AM_S = [(245, 150), (470, 150), (470, 300), (535, 300)]


def single_frame(
    *, am: bool = True, node: dict | None = None, ranks: tuple[dict, dict] = ({}, {})
) -> Frame:
    frame = Frame(SW, SH)
    frame.link(AM_S, dashed=True, dim=not am)
    for route, opts in zip(S_R, ranks, strict=True):
        frame.link(route, dim=opts.get("dim", False))
    frame.am(*AM1, dim=not am)
    frame.node(*SINGLE, "SINGLE", **(node or {}))
    for (x, y), opts, name in zip(RANKS1, ranks, ("rank0", "rank1"), strict=True):
        frame.card(x, y, name, **opts)
    return frame


def single_node() -> None:
    out = HERE / "single-node-lifecycle"
    out.mkdir(exist_ok=True)
    sx, sy = SINGLE
    (r0x, r0y), (r1x, r1y) = RANKS1
    status = (sx + 128, sy + 64)
    runtime = COLOURS["runtime"]

    # 1. Both ranks arrive at the Host Coordinator, which asks the AM to start.
    f = single_frame(node={"dim": True})
    coord = (AM1[0], 420)
    f.box(*coord, "Host Coordinator", colour=runtime, sub="waits for both ranks", size=20)
    f.arrow("runtime", [(r0x - 98, r0y), (AM1[0] + 40, r0y), (AM1[0] + 40, coord[1] + 34)],
            "ARRIVE", side=1, segment=0, start=8)
    f.arrow("runtime", [(r1x + 98, r1y), (r1x + 140, r1y), (r1x + 140, 690),
                        (AM1[0] - 40, 690), (AM1[0] - 40, coord[1] + 34)],
            "ARRIVE", side=-1, segment=2, start=8)
    f.arrow("runtime", [(AM1[0], coord[1] - 34), (AM1[0], AM1[1] + 70)], "BEGIN_OPERATION",
            side=-1)
    f.save(out / "00-host-collective-request.svg")

    # 2. The AM stages and commits the operation; the node acknowledges each request.
    f = single_frame(node={"glow": COLOURS["ack"]})
    f.exchange(AM_S, ("control", "STAGE, COMMIT"), ("ack", "ACK"), segment=0)
    f.text(*status, "ACTIVE", colour=COLOURS["ack"], size=22, anchor="start", weight=700)
    f.save(out / "01-configure-single-node.svg")

    # 3. START_GRANT releases the ranks.
    f = single_frame(node={"tick": True})
    f.text(*status, "ACTIVE", colour=COLOURS["ack"], size=22, anchor="start", weight=700)
    coord = (AM1[0], 400)
    f.box(*coord, "Host Coordinator", colour=runtime, size=22)
    f.arrow("runtime", [(AM1[0], AM1[1] + 70), (AM1[0], coord[1] - 22)], "START_GRANT", side=1)
    bus = 480
    f.wire("runtime", [(AM1[0], coord[1] + 22), (AM1[0], bus), (r1x - 60, bus)], start=MARGIN)
    for rx, ry in RANKS1:
        f.arrow("runtime", [(rx - 60, bus), (rx - 60, ry - 46)], start=0)
    f.text((r0x + r1x) / 2, bus - 12, "START", colour=runtime)
    f.save(out / "02-start-grant.svg")

    # 4. Both ranks send DATA for the same element range.
    f = single_frame(am=False)
    f.arrow("data", S_R[0][::-1], "DATA from rank0", side=1, segment=1)
    f.arrow("data", S_R[1][::-1], "DATA from rank1", side=-1, segment=1)
    f.box(sx, 500, "same range i", colour=COLOURS["data"], size=20)
    f.save(out / "03-submit-contributions.svg")

    # 5. The node sums the range.
    f = single_frame(am=False, node={"glow": COLOURS["data"]},
                     ranks=({"dim": True}, {"dim": True}))
    f.sigma(sx + 240, sy - 30, "result[i]")
    f.save(out / "04-reduce-range.svg")

    # 6. RESULT goes to rank1 only (REDUCE).
    f = single_frame(am=False, ranks=({"dim": True}, {"glow": COLOURS["result"]}))
    f.arrow("result", S_R[1], "RESULT result[i]", side=-1, segment=1)
    f.save(out / "05-deliver-result.svg")

    # 7. RELEASE frees the context.
    f = single_frame(ranks=({"dim": True}, {"dim": True}))
    f.exchange(AM_S, ("control", "RELEASE"), ("ack", "ACK"), segment=0)
    f.text(*status, "context freed", colour=COLOURS["ack"], size=22, anchor="start", weight=700)
    f.save(out / "06-release.svg")


# ---------------------------------------------------------------------------
# Spine-leaf: AM top left, root S0, leaves L0 and L1, four ranks.

TW, TH = 1320, 880
AM2 = (140, 150)
S0 = (700, 150)
L0, L1 = (380, 420), (1020, 420)
RANKS2 = ((210, 670), (550, 670), (850, 670), (1190, 670))
AM_S0 = [(215, 150), (585, 150)]
S0_L0 = [(640, 190), (640, 280), (470, 280), (470, 380)]
S0_L1 = [(760, 190), (760, 280), (930, 280), (930, 380)]


def leaf_rank(i: int) -> list[Point]:
    leaf = L0 if i < 2 else L1
    rx, ry = RANKS2[i]
    x = leaf[0] + (-60 if rx < leaf[0] else 60)
    return [(x, leaf[1] + 40), (x, 540), (rx, 540), (rx, ry - 46)]


def tree_frame(
    *, am: bool = True, nodes: dict[str, dict] | None = None, ranks: list[dict] | None = None,
) -> Frame:
    nodes = nodes or {}
    ranks = ranks or [{} for _ in RANKS2]

    def dim(name: str) -> bool:
        return nodes.get(name, {}).get("dim", False)

    frame = Frame(TW, TH)
    frame.link(AM_S0, dashed=True, dim=not am or dim("S0"))
    frame.link(S0_L0, dim=dim("S0") or dim("L0"))
    frame.link(S0_L1, dim=dim("S0") or dim("L1"))
    for i in range(4):
        frame.link(leaf_rank(i), dim=ranks[i].get("dim", False) or dim("L0" if i < 2 else "L1"))
    frame.am(*AM2, dim=not am)
    for name, (x, y) in (("S0", S0), ("L0", L0), ("L1", L1)):
        frame.node(x, y, name, **nodes.get(name, {}))
    for (x, y), opts, i in zip(RANKS2, ranks, range(4), strict=True):
        frame.card(x, y, f"rank{i}", **opts)
    return frame


# Where the note beside each node goes.
NOTE = {"S0": (935, 150), "L0": (185, 300), "L1": (1195, 300)}


def notes(frame: Frame, text: str, sub: str, colour: str) -> None:
    for x, y in NOTE.values():
        frame.box(x, y, text, colour=colour, sub=sub, size=18)


def spine_leaf() -> None:
    out = HERE / "reduce-lifecycle"
    out.mkdir(exist_ok=True)
    all_dim = {"S0": {"dim": True}, "L0": {"dim": True}, "L1": {"dim": True}}
    ticks = {"S0": {"tick": True}, "L0": {"tick": True}, "L1": {"tick": True}}
    dim_ranks = [{"dim": True}] * 4
    focus = [{"dim": True}, {"glow": COLOURS["result"]}, {"dim": True}, {"dim": True}]
    runtime = COLOURS["runtime"]

    # 1. Four ranks arrive; the coordinator asks the AM.
    f = tree_frame(nodes=all_dim)
    coord = (AM2[0], 470)
    f.box(*coord, "Host Coordinator", colour=runtime, sub="waits for all four ranks", size=20)
    bus = 800
    for rx, ry in RANKS2:
        f.wire("runtime", [(rx + 96, ry), (rx + 106, ry), (rx + 106, bus)])
    f.arrow("runtime", [(RANKS2[-1][0] + 106, bus), (60, bus), (60, coord[1] + 34)],
            "ARRIVE", side=-1, segment=0, start=0)
    f.arrow("runtime", [(AM2[0], coord[1] - 34), (AM2[0], AM2[1] + 70)], "BEGIN_OPERATION",
            side=-1)
    f.save(out / "01-host-collective-request.svg")

    # 2. One context per node; S0 relays the leaves' CONTROL frames unchanged.
    f = tree_frame()
    f.exchange(AM_S0, ("control", "STAGE, COMMIT"), ("ack", "ACK"))
    f.exchange(S0_L0, ("control", "for L0"), ("ack", "ACK"), segment=1)
    f.exchange(S0_L1, ("control", "for L1"), ("ack", "ACK"), segment=1)
    notes(f, "local context", "own bindings only", COLOURS["control"])
    f.save(out / "02-target-specific-switch-setup.svg")

    # 3. After every COMMIT ACK, START_GRANT releases the four ranks.
    f = tree_frame(nodes=ticks)
    coord = (AM2[0], 470)
    f.box(*coord, "Host Coordinator", colour=runtime, size=22)
    f.arrow("runtime", [(AM2[0], AM2[1] + 70), (AM2[0], coord[1] - 22)], "START_GRANT", side=-1,
            offset=-14)
    bus = 590
    f.wire("runtime", [(AM2[0], coord[1] + 22), (AM2[0], bus), (RANKS2[-1][0] - 60, bus)],
           start=MARGIN)
    for rx, ry in RANKS2:
        f.arrow("runtime", [(rx - 60, bus), (rx - 60, ry - 46)], start=0)
    f.text(700, bus - 12, "START", colour=runtime)
    f.save(out / "03-global-start-grant.svg")

    # 4. Each rank sends DATA to its leaf; the leaf answers with PROGRESS.
    f = tree_frame(am=False, nodes={"S0": {"dim": True}})
    for i in range(4):
        labelled = i in (0, 3)
        f.exchange(leaf_rank(i)[::-1], ("data", "DATA" if labelled else None),
                   ("progress", "PROGRESS" if labelled else None), segment=1)
    f.box(700, 600, "range i", colour=COLOURS["data"], size=22)
    f.save(out / "04-rank-contributions.svg")

    # 5. The leaves complete their partials.
    f = tree_frame(am=False, nodes={"S0": {"dim": True}, "L0": {"glow": COLOURS["data"]},
                                    "L1": {"glow": COLOURS["data"]}}, ranks=dim_ranks)
    f.sigma(150, L0[1] - 10, "partial0[i]")
    f.sigma(1235, L1[1] - 10, "partial1[i]")
    f.save(out / "05-local-reduction.svg")

    # 6. The partials go to S0 as DATA; S0 acknowledges each transfer with PROGRESS.
    f = tree_frame(am=False, nodes={"S0": {"glow": COLOURS["data"]}, "L0": {"tick": True},
                                    "L1": {"tick": True}}, ranks=dim_ranks)
    f.exchange(S0_L0[::-1], ("data", "DATA partial0[i]"), ("progress", "PROGRESS"), segment=1)
    f.exchange(S0_L1[::-1], ("data", "DATA partial1[i]"), ("progress", "PROGRESS"), segment=1)
    f.box(*NOTE["S0"], "result[i]", colour=COLOURS["data"], size=22)
    f.save(out / "06-root-reduction.svg")

    # 7. RESULT goes S0 -> L0 -> rank1, with PROGRESS on each hop.
    f = tree_frame(am=False, nodes={"S0": {"tick": True}, "L0": {"tick": True},
                                    "L1": {"dim": True}}, ranks=focus)
    f.exchange(S0_L0, ("result", "RESULT, path A"), ("progress", "PROGRESS A"), segment=0,
               back_segment=0)
    f.exchange(leaf_rank(1), ("result", "RESULT, path B"), ("progress", "PROGRESS B"),
               segment=2, back_segment=2)
    f.save(out / "07-result-and-acks.svg")

    # 8. Each node reports COMPLETE to the AM; the leaves' reports cross S0.
    f = tree_frame(nodes=ticks, ranks=focus)
    f.arrow("control", AM_S0[::-1], "COMPLETE from S0, L0, L1", side=1)
    f.arrow("control", S0_L0[::-1], "COMPLETE", side=1, segment=1)
    f.arrow("control", S0_L1[::-1], "COMPLETE", side=-1, segment=1)
    notes(f, "complete", "context still installed", COLOURS["ack"])
    f.save(out / "08-operation-complete.svg")

    # 9. RELEASE frees each context, and each node acknowledges it.
    f = tree_frame(ranks=dim_ranks)
    f.exchange(AM_S0, ("control", "RELEASE"), ("ack", "ACK"))
    f.exchange(S0_L0, ("control", "for L0"), ("ack", "ACK"), segment=1)
    f.exchange(S0_L1, ("control", "for L1"), ("ack", "ACK"), segment=1)
    notes(f, "context freed", "generation kept", COLOURS["ack"])
    f.save(out / "09-operation-release.svg")


if __name__ == "__main__":
    single_node()
    spine_leaf()
