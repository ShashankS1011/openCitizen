"""Short ordered groups. A brace or flue bay can enclose several screens."""

from __future__ import annotations

import random


_FRONTS = {
    "grand_starport": (
        ("intake", "manifold", "flue", "intake"),
        ("outrigger", "clerestory", "clerestory", "outrigger"),
        ("intake", "intake", "manifold", "outrigger"),
        ("outrigger", "intake", "flue", "outrigger"),
    ),
    "east_foundry": (
        ("flue", "manifold", "intake", "flue"),
        ("intake", "flue", "flue", "manifold"),
        ("intake", "manifold", "flue", "intake"),
    ),
    "hillside_oldtown": (
        ("arcade", "clerestory", "kiln", "arcade"),
        ("kiln", "arcade", "arcade", "clerestory"),
    ),
    "midtown_residential": (
        ("clerestory", "arcade", "kiln", "clerestory"),
        ("arcade", "clerestory", "clerestory", "arcade"),
        ("clerestory", "eclipse", "arcade", "clerestory"),
    ),
    "neon_underworld": (
        ("resonator", "kiln", "flue", "clerestory"),
        ("flue", "resonator", "clerestory", "kiln"),
    ),
    "capitol_civic": (
        ("arcade", "eclipse", "outrigger", "arcade"),
        ("outrigger", "arcade", "arcade", "outrigger"),
        ("arcade", "outrigger", "eclipse", "arcade"),
    ),
    "maritime_harbor": (
        ("outrigger", "manifold", "resonator", "outrigger"),
        ("manifold", "outrigger", "outrigger", "resonator"),
    ),
}


def _options(zone):
    return _FRONTS.get(zone, _FRONTS["grand_starport"])


def styles(zone):
    """Ordered families in a district. Unknown districts use the spaceport palette."""
    return tuple(dict.fromkeys(name for group in _options(zone) for name in group))


def sequence(zone, seed, count):
    """Coordinated frontage, from left to right. Use a common suite for its finishes."""
    if count < 0:
        raise ValueError("Negative bay count")
    rng = random.Random(seed)
    result = []
    while len(result) < count:
        remaining = count - len(result)
        n = 3 if remaining == 5 else min(remaining, 4)
        choices = []
        for arrangement in _options(zone):
            for start in range(5 - n):
                group = arrangement[start : start + n]
                if 1 < n and len(set(group)) == 1:
                    continue
                for row in (group, group[::-1]):
                    if result and row[0] == result[-1]:
                        continue
                    if any(
                        k in result[-2:] and k in row[:2]
                        for k in ("eclipse", "resonator", "manifold")
                    ):
                        continue
                    choices.append(row)
        if not choices:
            choices = [row[:n] for row in _options(zone)]
        result.extend(rng.choice(choices))
    return tuple(result)
