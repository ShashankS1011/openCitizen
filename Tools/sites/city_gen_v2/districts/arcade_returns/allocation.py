"""The same folded-metal detail can turn the corner, but not a second clock."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import shapely as s

from ...quarters.wards import unit
from . import survey, millwork


@dataclass(frozen=True)
class Installation:
    fit: survey.Fit
    style: str

    @property
    def name(self):
        return survey.PREFIX + self.fit.socket.profile + "_" + self.style

    def placements(self):
        yield [self.name, list(self.fit.pose)]
        yield from millwork.contents(self.fit)


def conflicts(sites):
    """Conservative 3D prism test including every upright and shelf."""
    pieces = [(i, f, z, h) for i, q in enumerate(sites) for f, z, h in q.volumes()]
    if not pieces:
        return {}
    ids, shapes, feet, tops = map(np.asarray, zip(*pieces, strict=True))
    a, b = s.STRtree(shapes).query(shapes, predicate="dwithin", distance=0.012)
    both = (ids[a] < ids[b]) & (feet[a] < tops[b] + 0.012) & (feet[b] < tops[a] + 0.012)
    pairs = defaultdict(set)
    for i, j in zip(ids[a[both]], ids[b[both]]):
        pairs[int(j)].add(int(i))
    return pairs


def schedule(fits):
    """Prioritize the long civic frontage for one observation clock per block."""
    clocks = {}
    for q in fits:
        if q.district == "capitol_civic" and q.socket.profile == "case" and q.socket.face == "rear":
            clocks.setdefault(q.bid, []).append(q)
    winners = {min(group, key=lambda p: (-p.socket.wing, p.index)) for group in clocks.values()}
    vaults = defaultdict(set)
    fits = sorted(fits, key=lambda q: (q.socket.profile == "soffit", q.index, q.socket.address))
    pairs = conflicts(fits)
    chosen = set()
    for i, q in enumerate(fits):
        if chosen.intersection(pairs.get(i, ())):
            continue
        if q.socket.profile == "soffit" and vaults[q.index] != {-1, 1}:
            continue
        style = _style(q, q in winners)
        if not style:
            continue
        if q.socket.profile == "vault":
            vaults[q.index].add(q.socket.wing)
        chosen.add(i)
        yield Installation(q, style)


def _style(q, clock):
    seat = q.socket
    bay = seat.bay
    profile = seat.profile
    sector = unit("exchanger", q.index, seat.face, 0 if seat.face == "arcade" else seat.wing)
    port = q.trade in {"hangar", "freight", "quay", "tackle", "pier", "works", "kiln"}
    workshop = port or (q.district == "grand_starport" and sector < 0.43)
    hot = "steel" if workshop else "brass"
    if profile in ("vault", "soffit"):
        return "quench" if workshop else "palm"
    if profile == "retail":
        return "market" if seat.wing > 0 else "optics"
    if profile == "cornice":
        return "louver" if workshop else "awning"
    if profile == "insert":
        return "register" if workshop else "fold"
    if profile in ("brow", "louver"):
        if q.mount == survey.EMBASSY:
            # One continuous fluted centre pier between two weather screens.
            return "fin" if bay else "comb"
        if workshop:
            return "fin" if bay == 2 and sector > 0.53 else "baffle"
        if not bay and q.district == "capitol_civic":
            return "comb"
        return "comb" if (bay + int(sector < 0.45)) % 2 == 0 else "fin"
    if q.mount == survey.EMBASSY:
        return "orrery" if not bay else "arbor"
    if clock:
        return "orrery"
    if seat.face == "arcade":
        if seat.wing > 0:
            return "arbor"
        return "compressor" if workshop else hot
    if seat.face == "rear":
        if not bay:
            return "compressor" if workshop else "arbor"
        return hot
    if seat.face == "flank":
        if bay == 0 and sector < 0.62:
            return None
        if bay == 1:
            return "compressor" if workshop else "arbor"
        if bay == 3:
            return hot
        return "arbor" if sector > 0.88 else hot
    raise ValueError(("Unknown gallery bay", seat))
