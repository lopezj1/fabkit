"""Unit constants and conversions shared across the packages."""

import re

G_PER_OZ = 28.349523125


def g_to_oz(grams: float) -> float:
    return grams / G_PER_OZ


def oz_to_g(ounces: float) -> float:
    return ounces * G_PER_OZ


def parse_duration(text: str) -> int:
    """'1d 2h 17m 35s' → seconds."""
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    parts = re.findall(r"(\d+)\s*([dhms])", text)
    if not parts:
        raise ValueError(f"unrecognised duration {text!r}")
    return sum(int(n) * units[u] for n, u in parts)
