"""Injectable RNG helper for deterministic testing."""

import random as _random


def make_rng(seed=None) -> _random.Random:
    """Return a seeded Random instance (or unseeded if seed is None)."""
    return _random.Random(seed)
