"""Peercoin-Einheiten.

Verifiziert in Peercoin Core 0.15.2 (consensus/amount.h): COIN = 1_000_000,
CENT = 10_000. Das sind 6 Dezimalstellen, NICHT 10**8 wie bei Bitcoin.
"""
from __future__ import annotations

COIN = 1_000_000
CENT = 10_000
DECIMALS = 6


def format_ppc(units: int) -> str:
    """Einheiten -> PPC-Text ohne Rundungsfehler, z. B. 50_000_000 -> '50'."""
    if not isinstance(units, int) or isinstance(units, bool):
        raise TypeError("units must be int")
    sign = "-" if units < 0 else ""
    whole, frac = divmod(abs(units), COIN)
    if frac == 0:
        return f"{sign}{whole}"
    return f"{sign}{whole}.{frac:0{DECIMALS}d}".rstrip("0")


def parse_ppc(text: str) -> int:
    """PPC-Text -> Einheiten. Mehr als 6 Nachkommastellen sind ein Fehler."""
    t = text.strip()
    neg = t.startswith("-")
    if neg:
        t = t[1:]
    if not t or t.count(".") > 1 or not t.replace(".", "").isdigit():
        raise ValueError(f"invalid PPC amount: {text!r}")
    whole, _, frac = t.partition(".")
    if len(frac) > DECIMALS:
        raise ValueError("too many decimal places (max 6)")
    value = int(whole or "0") * COIN + int((frac + "0" * DECIMALS)[:DECIMALS])
    return -value if neg else value
