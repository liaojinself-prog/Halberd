"""Strategy registry: name -> class."""

from __future__ import annotations

from .base import BuyHold, Momentum, MovingAverageCross, Strategy

REGISTRY: dict[str, type[Strategy]] = {
    BuyHold.name: BuyHold,
    MovingAverageCross.name: MovingAverageCross,
    Momentum.name: Momentum,
}


def build_strategy(name: str, params: dict | None = None) -> Strategy:
    """Instantiate a registered strategy by name."""
    try:
        cls = REGISTRY[name]
    except KeyError:
        available = ", ".join(sorted(REGISTRY))
        raise KeyError(f"unknown strategy '{name}'; available: {available}") from None
    return cls(**(params or {}))


__all__ = [
    "REGISTRY",
    "BuyHold",
    "Momentum",
    "MovingAverageCross",
    "Strategy",
    "build_strategy",
]
