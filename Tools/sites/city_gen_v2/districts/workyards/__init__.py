"""Overhaul yards, quiet courts and evening markets off actual streets."""

from __future__ import annotations

from dataclasses import replace

from ...urban_blocks.plans import union
from ..promenade import offset
from . import access, layout


def plan(out):
    """Open a service street before fitting the small rain gardens and goods."""
    for bank in tuple(out.banks):
        if bank.role != "service":
            continue
        passage = access.route(out, bank)
        if not passage:
            continue
        # Original survey airspace does not yet know the new cantilevers.
        air = {h: out.t.space(h).difference(out.ground.high) for h in (4.5, 6.8, 8.8)}
        mood = layout.street_trade.sample(out.t, *bank.anchor)
        yard = layout.fit(bank, passage, air, mood)
        if not (yard.items or yard.details or yard.stands):
            continue
        cut = offset(union(lane.pavement for lane in passage.lanes), 0.21)
        banks = []
        for other in out.banks:
            if other is bank:
                banks.extend(yard.islands)
            elif other.role == "green" and other.base.intersects(cut):
                banks.extend(layout._parts(other, other.base.difference(cut), other.seed, "green"))
            else:
                banks.append(other)
        out = replace(
            out,
            yards=[*out.yards, yard],
            banks=banks,
            stands=[*out.stands, *yard.stands],
            details=[*out.details, *yard.details],
        )
        out.ground.block.outside = out
    return out
