"""Let equally handed rooms without replanning a street.

First secure the physical frontage and opening with tenure.rent. Then let
that *same* envelope to a maker selected from its district and local uses.
A short-range separation keeps a second instance out of the same shop row.
The wider neighbourhood preference changes gradually across plot edges.
"""

from collections import defaultdict
from math import hypot, log
from ..quarters.wards import unit, field
from .catalogue import LEFT, RIGHT, DISPLAY, UNITS, PREFIX

# Retain the original occupied rooms and fish stand in the pool.
HANDED = {
    "tn50_apothecary": LEFT,
    "nl41_dye": LEFT,
    "tn50_chart": RIGHT,
    "nl41_splice": RIGHT,
    "nl41_ice": DISPLAY,
}
OPTIONS = {
    seat: tuple(
        key for key, spec in {**HANDED, **{PREFIX + k: v for k, v in UNITS.items()}}.items() if spec == seat
    )
    for seat in (LEFT, RIGHT, DISPLAY)
}

NEARBY = {
    "capitol_civic": ("luthier", "apothecary", "orrery", "brocade", "locker"),
    "midtown_residential": ("luthier", "kelp", "brocade", "steam", "bloom"),
    "hillside_oldtown": ("relic", "dye", "steam", "camera", "bloom"),
    "east_foundry": ("armature", "courier", "splice", "relay", "aerator"),
    "neon_underworld": ("pulse", "dye", "camera", "steam", "locker"),
    "grand_starport": ("courier", "armature", "pressure", "relay", "locker"),
    "maritime_harbor": ("kelp", "courier", "chart", "pressure", "ice"),
}
TRADES = {
    "lantern": ("kelp", "steam", "bloom"),
    "terrace": ("luthier", "brocade", "bloom"),
    "council": ("apothecary", "brocade", "locker"),
    "bourse": ("luthier", "orrery", "locker"),
    "quay": ("kelp", "chart", "ice"),
    "pier": ("courier", "pressure", "ice"),
    "tackle": ("armature", "pressure", "aerator"),
    "freight": ("courier", "relay", "locker"),
    "hangar": ("armature", "pressure", "aerator"),
    "works": ("armature", "splice", "aerator"),
    "kiln": ("relic", "relay", "aerator"),
    "pottery": ("relic", "steam", "bloom"),
    "bazaar": ("dye", "brocade", "bloom"),
    "kitchen": ("kelp", "steam", "ice"),
    "after": ("pulse", "camera", "locker"),
    "spark": ("pulse", "splice", "aerator"),
}


class Leases:
    """Deterministic tenant selection for one lot, in tenure.rent's wall order.

    The history never crosses addresses. Adjacent lots share the district and
    market fields, and may still host the same trade. A larger area can be
    rebuilt in any order without changing the selections of its neighbours.
    """

    def __init__(self, site):
        self.site = site
        self.history = defaultdict(list)

    def weight(self, key, x, y):
        c = self.site.climate
        role = key[5:]
        score = 1.0
        if role in NEARBY.get(self.site.district, ()):
            score *= 3.8
        if role in TRADES.get(c.trade, ()):
            score *= 1.9
        if role in ("orrery", "brocade", "luthier", "apothecary", "bloom"):
            score *= 0.39 + 1.46 * c.wealth
        if role in ("armature", "pressure", "splice", "aerator"):
            score *= 0.51 + 1.23 * c.industry
        if role in ("pulse", "camera", "relic"):
            score *= 0.59 + 1.33 * c.wear
        return score * (0.5 + field(x, y, 64.0, "tenant " + role))

    def choose(self, base, axis):
        if base not in HANDED:
            return base
        x, y = (round(v, 4) for v in self.site.axis.xy(axis.x, axis.y))

        def score(key):
            points = self.history[key]
            nearest = min((hypot(x - a, y - b) for a, b in points), default=100.0)
            # Exhaust nearby alternatives before allowing a duplicate. On
            # a long exposed edge prefer a recurrence at the far end.
            use = (1.0 + 0.57 * len(points)) * (2.87 if nearest < 24.0 else 1.0)
            salt = unit(self.site.bid, "tenant", x, y, key)
            priority = self.weight(key, x, y) * (1.39 if key == base else 1.0)
            # Where setbacks tie, use a weighted exponential draw. Increasing
            # a role's weight changes its own score without redrawing its peers.
            return min(nearest, 13.5), log(max(salt, 1.0e-12)) * use / priority

        pick = max(OPTIONS[HANDED[base]], key=score)
        self.history[pick].append((x, y))
        return pick
