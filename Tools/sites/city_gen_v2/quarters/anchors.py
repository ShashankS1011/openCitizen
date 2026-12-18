"""Place large existing buildings on appropriate streets. Do not clone a unique landmark."""
from collections import Counter
from dataclasses import dataclass
from math import ceil

import shapely as s

from .plan import Parcel
from .ribbons import strips


# Select a complementary mix rather than sampling the entire global library equally.
# Entries name substrings of the reserved site inventory. No new shell changes old IDs.
USES = {
    'capitol_civic': ('embassy_pavilion', 'diagrid_corporate', 'cylindrical_atrium',
                      'stepped_terrace_apartments', 'cantilever_research_lab', 'botanical_greenhouse',
                      'courthouse_hall', 'skybridge_arcade', 'courtyard_block', 'dense_midrise_row'),
    'midtown_residential': ('hillside_terrace', 'stepped_terrace_apartments', 'skybridge_arcade',
                            'diagrid_corporate', 'botanical_greenhouse', 'dense_midrise_row',
                            'sawtooth_workshop', 'cantilever_research_lab', 'concrete_tenement'),
    'east_foundry': ('sawtooth_workshop', 'modular_container_flats', 'weathered_foundry',
                     'cantilever_research_lab', 'dense_midrise_row', 'concrete_tenement',
                     'bulk_cryo_transfer', 'sorting_warehouse', 'trade_guildhall'),
    'grand_starport': ('cantilever_research_lab', 'skybridge_arcade', 'trade_guildhall',
                       'modular_container_flats', 'dense_midrise_row', 'sawtooth_workshop',
                       'commercial_galleria', 'harbor_maritime', 'diagrid_corporate'),
    'maritime_harbor': ('harbor_maritime', 'skybridge_arcade', 'trade_guildhall', 'sawtooth_workshop',
                        'stepped_terrace_apartments', 'weathered_foundry', 'hillside_terrace',
                        'concrete_tenement', 'dense_midrise_row'),
    'hillside_oldtown': ('hillside_terrace', 'stepped_terrace_apartments', 'botanical_greenhouse',
                         'skybridge_arcade', 'sawtooth_workshop', 'harbor_maritime',
                         'concrete_tenement', 'courtyard_block', 'weathered_foundry'),
    'neon_underworld': ('underworld_noodle', 'concrete_tenement', 'skybridge_arcade',
                        'modular_container_flats', 'weathered_foundry', 'sawtooth_workshop',
                        'dense_midrise_row', 'stepped_terrace_apartments'),
}


@dataclass(frozen=True)
class Anchor:
    key: str
    width: float
    depth: float
    height: float
    dx: float
    dy: float


def stock(site, catalogue):
    ids = site.city['block_part_ids']
    groups = {}
    for zone, uses in USES.items():
        models = []
        for token in uses:
            key, = [k for k in ids if token in k]
            x, y, z, u, v, h = catalogue[key]['extent']
            if z > .04:
                raise ValueError(f'{key} does not have a ground bearing base')
            models.append(Anchor(key, u-x+.04, v-y+.04, h, -(x+u)/2, -(y+v)/2))
        groups[zone] = tuple(models)
    return groups


def arrange(block, group):
    """The larger plots act as termini for the small courts.

    Avoid centering all structures on their lots: anchor to a block edge or
    another visible building line. Leave room for the shorter secondary rows.
    """
    if block.free.area < 395:
        return []
    units = group[block.zone]
    plot = block.plot
    p0 = len(block.parcels)
    # Keep a larger forecourt at major city gateways. Small anchors may flank,
    # but may not take over, the transit apron at the heart of the Capitol.
    max_area = min(.53*block.free.area, .34*block.plot.area)
    civic = block.zone == 'capitol_civic'
    if block.id == 729:
        max_area *= .72
    depth_bins = sorted({ceil(a.depth*2+.4)*.5 for a in units})
    min_width = min(a.width for a in units)
    runs = strips(block, depth_bins, min_width, step=.9, limit=3)
    scores = []
    for ribbon in runs:
        for k, a in enumerate(units):
            if not 0 <= ribbon.depth-a.depth <= 1.64 or a.width > ribbon.width:
                continue
            m2 = a.width*a.depth
            # Favor a complete frontage, moderate height and a less used type.
            score = ((.88 + .34*block.sequence.random()) * (m2**.48) *
                     (1.18 - .023*k) * (1.23 if a.height>32 else 1.) /
                     (1. + min(block.addresses[a.key], 2)*.18))
            if civic and a.height > 38:
                score *= 1.22
            scores.append((score, ribbon, a))
    placed = 0.
    hist = Counter()
    for score, ribbon, a in sorted(scores, key=lambda p: -p[0]):
        if placed > max_area:
            break
        m2 = a.width*a.depth
        if hist[a.key]:
            continue
        # Keep the remaining plaza usable. Preserve a small lot for secondary rows.
        if m2 > max_area*1.12 and block.free.area < 1.6*m2:
            continue
        if not any(p.area >= m2 for p in s.get_parts(block.free)):
            break
        edges = [-1, 1] if ribbon.width > a.width+3 else [0]
        if block.sequence.random() < .5:
            edges.reverse()
        proposals = []
        for sign in edges:
            for reverse in (False, True):
                axis = ribbon.seat(a.width, a.depth, sign, reverse)
                proposal = Parcel(block.id, a.key, axis, block.z, a.width, a.depth,
                                  a.height, a.dx, a.dy)
                if block.admits(proposal):
                    horizon = axis.line(-a.width*.38, -a.depth/2, a.width*.38, -a.depth/2)
                    facing = min(plot.exterior.distance(horizon), block.avenue.distance(horizon)
                                 if not block.avenue.is_empty else 100.)
                    proposals.append((facing, proposal))
        if proposals:
            _, chosen = min(proposals, key=lambda x: x[0])
            block.add([chosen], gap=2.6)
            hist[a.key] += 1
            placed += m2
    return block.parcels[p0:]

