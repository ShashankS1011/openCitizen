"""Site-specific constraints on the district generator.

Rows here are original city addresses, before inserting or removing any
later work. Daughters of the chosen sites are removed by the same registry.
"""
from ..quarters.renewal import load
from ..urban_blocks.night_market import RETIRE


COAST=(113,909,112,111)
MUSIC=(701,689,702,703)

# Give the cooling garden a view of the water. Preserve the overhead walk,
# the two shopping arcades, the playing garage and every live interaction.
# Remove the empty upper storage shed and an unoccupied shed in the yard.
RENEW={
    113:(), 701:RETIRE, 112:(),
    909:(610,611,616,617),
    111:(978,979,980,981,986),
    689:(246,247), 702:(), 703:(),
}


def selection(ids):
    registry=load()
    out={}
    for bid in ids:
        rows=RENEW.get(bid,())
        if set(rows)-set(registry.offers(bid)):
            raise ValueError(f'Cannot change requested property on block {bid}')
        if rows:out[bid]=tuple(rows)
    return out
