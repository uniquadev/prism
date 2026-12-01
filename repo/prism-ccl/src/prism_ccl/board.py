"""Station addresses of the PRISM board builds.

The U280 top is built with its node and manager addresses (LOCAL_MAC_BASE and
MANAGER_MAC of prism_u280_top); a host that drives it plays the manager and
the ranks under these addresses.
"""

from __future__ import annotations

from dataclasses import dataclass

from .domain.ethernet import MacAddress


@dataclass(frozen=True, slots=True, kw_only=True)
class BoardAddresses:
    node: MacAddress
    manager: MacAddress
    ranks: tuple[MacAddress, ...]


U280 = BoardAddresses(
    node=MacAddress("02:50:52:49:53:00"),
    manager=MacAddress("02:50:52:49:53:ff"),
    ranks=(MacAddress.local(0x0A), MacAddress.local(0x0B)),
)
