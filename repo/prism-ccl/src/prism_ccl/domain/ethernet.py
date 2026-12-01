"""Ethernet station addresses and the endpoint IDs the protocol reserves."""

from __future__ import annotations

# The control plane of every node answers at this endpoint.
CONTROL_ENDPOINT = 0xFFFE
# Marks an absent endpoint or rank ID in a record (no parent, a PRISM peer).
NO_ENDPOINT = 0xFFFF


class MacAddress(bytes):
    """A six-byte Ethernet address.

    Built from text in the usual notation or from six raw bytes, and printed in
    the usual notation. It is a ``bytes`` object, so frames are built and
    compared with it directly::

        node = MacAddress("02:50:52:49:53:00")
        frame[:6] == node
    """

    def __new__(cls, value: str | bytes) -> MacAddress:
        if isinstance(value, str):
            digits = value.replace(":", "").replace("-", "")
            try:
                raw = bytes.fromhex(digits)
            except ValueError:
                raise ValueError(f"not a MAC address: {value!r}") from None
        else:
            raw = bytes(value)
        if len(raw) != 6:
            raise ValueError(f"a MAC address has six bytes, not {len(raw)}: {value!r}")
        return super().__new__(cls, raw)

    @classmethod
    def local(cls, index: int) -> MacAddress:
        """The locally administered unicast address 02:00:00:00:00:00 plus ``index``."""
        if not 0 <= index < 1 << 40:
            raise ValueError(f"local MAC index out of range: {index}")
        return cls(((0x02 << 40) | index).to_bytes(6, "big"))

    def __str__(self) -> str:
        return self.hex(":")

    def __repr__(self) -> str:
        return f"MacAddress('{self}')"
