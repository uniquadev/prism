"""The reductions both backends run: the ones of ``prism-single`` and the board suite."""

from __future__ import annotations

from prism_ccl.application.single import SingleBinding
from prism_ccl.application.software import Scenario
from prism_ccl.cli.single_run import reduction
from prism_ccl.domain.model import ConcreteFormat, OperationKey, ResultWirePolicy
from prism_ccl.domain.numbers import ExactValue, round_native

ELEMENTS = 4096
PAIRS = (
    ("FP32", "FP32"),
    ("FP32", "AUTO"),
    ("FP32", "KULISCH"),
    ("BF16", "BF16"),
    ("FP16", "FP16"),
    ("INT8", "INT8"),
    ("INT8", "AUTO"),
    ("BF16", "KULISCH"),
)


def operation(
    pair: tuple[str, str], key: OperationKey, elements: int = ELEMENTS
) -> tuple[Scenario, SingleBinding, tuple[ExactValue, ...]]:
    """Two ranks of ``elements`` values reduced to rank 1 by the U280 build (280-bit Kulisch)."""
    return reduction(ConcreteFormat[pair[0]], ResultWirePolicy[pair[1]], elements, key=key)


def correct(pair: tuple[str, str], outcome, expected: tuple[ExactValue, ...]) -> bool:
    """The exact sums, and for a native output also its rounded bits."""
    if outcome.rank_values != {1: expected}:
        return False
    if pair[1] in ("AUTO", "KULISCH"):
        return True
    native = ConcreteFormat[pair[1]]
    return outcome.rank_bits == {1: tuple(round_native(value, native) for value in expected)}
