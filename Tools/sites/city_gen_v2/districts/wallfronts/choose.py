"""Give each frontage one trade, with quiet piers and bare wall between.

A wall is read as a whole from across the street and as a single bay on foot.
Decide the family by ward and frontage first. The bays then follow a mirrored
rhythm about the centre of that wall. A course with any blocked bay is dropped.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re

from ...quarters.wards import field, unit
from . import coats
from .layout import PROFILES
from .stock import PREFIX


@dataclass(frozen=True)
class Theme:
    """Leading part and its quieter partner in each of the three frames."""
    tall: tuple
    bay: tuple
    slim: tuple


THEMES = {
    "workshop": Theme(("shoptall_slate", "piers_steel"), ("shop_slate", "cargo_amber"), ("pipes_copper", "screen_ink")),
    "breaker": Theme(("shoptall_rust", "piers_steel"), ("cargo_amber", "shop_slate"), ("pipes_copper", "screen_ink")),
    "cooling": Theme(("airtall_blue", "piers_steel"), ("shop_slate", "house_blue"), ("pipes_copper", "screen_ink")),
    "freight": Theme(("cargotall_slate", "shoptall_slate"), ("cargo_amber", "shop_slate"), ("pipes_copper", "screen_ink")),
    "homes": Theme(("house_teak", "piers_stone"), ("house_teak", "house_teak"), ("drying_teak", "screen_ink")),
    "quayside": Theme(("house_blue", "piers_stone"), ("house_blue", "house_blue"), ("screen_ink", "drying_teak")),
    "civic": Theme(("inlaytall_pearl", "piers_stone"), ("inlay_pearl", "inlay_pearl"), ("screen_ink", "screen_ink")),
    "gallery": Theme(("inlaytall_pearl", "piers_stone"), ("inlay_night", "inlay_night"), ("screen_ink", "screen_ink")),
    "footing": Theme(("piers_steel", "airtall_blue"), ("shop_slate", "shop_slate"), ("screen_ink", "pipes_copper")),
    "after": Theme(("airtall_blue", "piers_steel"), ("inlay_night", "shop_slate"), ("pipes_copper", "screen_ink")),
}

# Shares of the themes found in each trade. The first is the local character.
TRADES = {
    "council": (("civic", .8), ("gallery", .2)),
    "bourse": (("civic", .5), ("gallery", .5)),
    "terrace": (("civic", .4), ("quayside", .4), ("gallery", .2)),
    "quay": (("quayside", .45), ("gallery", .25), ("cooling", .3)),
    "lantern": (("homes", .6), ("quayside", .25), ("gallery", .15)),
    "kitchen": (("homes", .4), ("cooling", .35), ("quayside", .25)),
    "pottery": (("homes", .55), ("quayside", .25), ("workshop", .2)),
    "bazaar": (("homes", .45), ("freight", .25), ("quayside", .3)),
    "pier": (("quayside", .35), ("freight", .3), ("cooling", .35)),
    "tackle": (("workshop", .35), ("breaker", .25), ("freight", .4)),
    "freight": (("freight", .5), ("cooling", .3), ("workshop", .2)),
    "hangar": (("workshop", .45), ("cooling", .35), ("freight", .2)),
    "works": (("workshop", .4), ("breaker", .3), ("cooling", .3)),
    "kiln": (("breaker", .6), ("workshop", .25), ("cooling", .15)),
    "after": (("after", .7), ("breaker", .3)),
    "spark": (("after", .5), ("cooling", .5)),
}

NEAR = 8.5              # Passers-by keep to within this mean distance.
# People live behind these walls, whatever the trade of the street.
DWELLING = re.compile("resid|tenement|apartment|townhouse|townhomes|rowhouse|hab_|crescent|terrace_house")
HOUSES = ("homes", .45), ("quayside", .35), ("civic", .2)

LEAST = 4.0             # Metres of relief that a wall must offer.
BLOCK = 6               # Bays on one block after its plain boxes.
# Rows of houses that are plain on three sides. Whole streets consist of them, so
# they do not share the few bays of a mixed block.
ROWS = {"cdi3_hillside_terrace_townhomes_24m", "st2_arcade_townhouse_narrow_12m", "st2_arcade_townhouse_wide_20m",
        "cdi_sawtooth_workshop_lofts_32m", "cdi_civic_library_pavilion_32m", "cdi_stepped_terrace_apartments_32m"}
ROW = 4, 3, 2           # Bays on the first, second and third wall of such a house.
WALL = 6                # Most bays on one wall.
BOX = 4                 # The same for a plain box.
COATED = 3              # And under a coat, unless the walk runs right past it.
CLOSE = 3.0
# Broad panelled sheds. Their bare gables are the largest plain walls on foot.
HALLS = {"st2_trade_guildhall_32m"}
HALL = 5, 3, 3          # Bays on the first, second and third wall.
ACROSS = 24.            # They are seen from across a yard, not only in passing.


def theme(q):
    """Blocks keep one main trade. A side street may show the next."""
    if q.mount in coats.BOXES:
        return coats.design(q.mount, q.bid, q.index, q.run.angle)[1]
    shares = HOUSES if DWELLING.search(q.mount) else TRADES[q.trade]
    x, y = q.pose[:2]
    roll = .62*unit(q.bid, "wall trade")+.38*field(x, y, 64., "wall trade")
    for name, share in shares:
        roll -= share
        if roll <= 0.:
            return name
    return shares[0][0]


def rhythm(n):
    """Lead or partner, mirrored about the middle of a wall."""
    if n == 1:
        return "a"
    if n == 2:
        return "aa"
    # The partner frames each leading bay, and long walls close with it.
    start = "b" if n % 2 else "a"
    other = "a" if start == "b" else "b"
    return "".join(start if min(i, n-1-i) % 2 == 0 else other for i in range(n))


def walls(fits, blocked, hidden=()):
    """Whole, unobstructed courses that show, grouped by the wall on which they stand."""
    seats = defaultdict(list)
    for i, q in enumerate(fits):
        seats[q.index, q.seat].append(i)
    found = defaultdict(list)
    for (index, _), ids in sorted(seats.items()):
        first = fits[ids[0]]
        if first.mount == coats.FLANK or len(ids) != first.count or any(i in blocked for i in ids):
            continue
        # Nobody sees relief behind a row of shops, and it would use up the block's share.
        if 2*sum(i in hidden for i in ids) > len(ids):
            continue
        found[index, first.run.angle].append(ids)
    return found


def select(fits, blocked, hidden=()):
    """Plain corner boxes and rows of houses first, then the barest public wall of every other host."""
    hosts = defaultdict(list)
    for (index, angle), seats in walls(fits, blocked, hidden).items():
        sizes = [PROFILES[fits[i].style] for ids in seats for i in ids]
        near = sum(fits[i].distance for ids in seats for i in ids)/len(sizes)
        # A single narrow frame on a big wall would look like a sticker.
        reach = ACROSS if fits[seats[0][0]].mount in HALLS | ROWS else NEAR
        if near <= reach and sum(v.width for v in sizes) >= LEAST:
            # The largest blank walls matter most, then those close to a walk.
            area = sum(v.width*v.height for v in sizes[:6])
            hosts[index].append((round(.46*near-.2*area, 3), angle, seats, near))
    blocks = defaultdict(list)
    for index, rows in sorted(hosts.items()):
        for order, (score, angle, seats, near) in enumerate(sorted(rows, key=lambda r: r[:2])):
            box = coats.BOXES.get(fits[seats[0][0]].mount)
            wide = max(fits[ids[0]].run.width for ids in seats) >= 6.4
            limit = None if box is None else COATED if box[0] and near > CLOSE else BOX-order
            hall = fits[seats[0][0]].mount in HALLS and order < len(HALL)
            row = box is None and fits[seats[0][0]].mount in ROWS and order < len(ROW)
            if hall or row:
                limit = (HALL if hall else ROW)[order]
            # A coat alone answers for the second side of its building.
            if hall or row or order == 0 or order == 1 and (wide if box is None else not box[0]):
                blocks[fits[seats[0][0]].bid].append((box is None and not hall and not row, order, score, index, angle, seats, limit))
    chosen = []
    for bid, rows in sorted(blocks.items()):
        room = BLOCK
        for other, _, _, _, _, seats, limit in sorted(rows, key=lambda r: r[:5]):
            # Plain boxes come first and use only half of the share.
            # A wall that is begun is also finished.
            if other and room < 2:
                continue
            row = dress(fits, seats, int(room) if other else limit)
            if other and sum(PROFILES[fits[i].style].width for i, _ in row) < LEAST:
                continue
            chosen.extend(row)
            if fits[seats[0][0]].mount not in ROWS:
                room -= len(row) if other else .6*len(row)
    return sorted(chosen)


def dress(fits, seats, room):
    """Name the bays along one wall from left to right.

    Openings and seams split a wall into courses. Each course is shortened from
    both ends, so it stays in the middle of its own field, and has its own
    rhythm. All courses on a wall share one trade.
    """
    def along(ids):
        run = fits[ids[0]].run
        return .5*(run.left+run.right), fits[ids[0]].seat
    room = min(room, WALL)
    groups = sorted(seats, key=along)
    whole = sum(map(len, groups)) <= room
    while not whole and len(groups) > max(1, room//2):
        groups = groups[1:-1] if len(groups) > 2 else [max(groups, key=len)]
    share = max(2, room//len(groups)) if groups else 0
    rows = []
    for ids in groups:
        while not whole and len(ids) > share:
            ids = ids[1:-1]
        rows.append(ids)
    if not any(rows):
        return []
    look = THEMES[theme(fits[max(rows, key=len)[0]])]
    return [(i, PREFIX+getattr(look, fits[i].style)[mark == "b"])
            for ids in rows for i, mark in zip(ids, rhythm(len(ids)))]
