"""Bit masks of the wire records, built from and read back as domain values.

Each mask rejects bits the protocol does not assign (``FlagBoundary.STRICT``),
so decoding a record validates its mask in the same step::

    FormatMask.of({ConcreteFormat.INT8, ConcreteFormat.FP32})   # 0b01001
    FormatMask(0b01001).formats                                  # {INT8, FP32}
    FormatMask(0x40)                                             # ValueError
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import FlagBoundary, IntFlag

from ..domain.model import ConcreteFormat


class FormatMask(IntFlag, boundary=FlagBoundary.STRICT):
    """Concrete formats a context or binding accepts."""

    INT8 = 1 << 0
    FP16 = 1 << 1
    BF16 = 1 << 2
    FP32 = 1 << 3
    KULISCH = 1 << 4

    @classmethod
    def of(cls, formats: Iterable[ConcreteFormat]) -> FormatMask:
        mask = cls(0)
        for fmt in formats:
            mask |= cls[ConcreteFormat(fmt).name]
        return mask

    @property
    def formats(self) -> frozenset[ConcreteFormat]:
        return frozenset(ConcreteFormat[flag.name] for flag in self if flag.name is not None)


class MtuMask(IntFlag, boundary=FlagBoundary.STRICT):
    """Ethernet payload MTUs a node negotiates."""

    MTU_576 = 1 << 0
    MTU_1500 = 1 << 1
    MTU_9000 = 1 << 2

    @classmethod
    def of(cls, mtus: Iterable[int]) -> MtuMask:
        mask = cls(0)
        for mtu in mtus:
            try:
                mask |= cls[f"MTU_{mtu}"]
            except KeyError:
                raise ValueError(f"MTU {mtu} has no capability bit") from None
        return mask

    @property
    def mtus(self) -> tuple[int, ...]:
        return tuple(int(flag.name.removeprefix("MTU_")) for flag in self if flag.name is not None)


class CapabilityFlags(IntFlag, boundary=FlagBoundary.STRICT):
    """Node resources a capability record advertises."""

    SHARED_PORT_DEMUX = 1 << 0
    MULTI_NODE_ROLES = 1 << 1


class BindingFlags(IntFlag, boundary=FlagBoundary.STRICT):
    """Flags of an endpoint binding."""

    RESULT_ENABLED = 1 << 0


class ProgressFlags(IntFlag, boundary=FlagBoundary.STRICT):
    """Flags of a PROGRESS header."""

    COMPLETE = 1 << 0


class DataFlags(IntFlag, boundary=FlagBoundary.STRICT):
    """Flags of a DATA or RESULT header."""

    LAST = 1 << 0
    ACCUMULATION_INEXACT = 1 << 1
