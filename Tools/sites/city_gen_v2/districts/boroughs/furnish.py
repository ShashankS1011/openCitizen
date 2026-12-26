"""Inherit actual settings and the way neighbours on one street use them."""

from __future__ import annotations

from collections import Counter
from math import hypot, floor

from ...quarters.wards import unit
from .. import everyday, street_trade as trade
from . import modules, siting


# From left to right on an occupied elevation. A place to stop is always
# beside a laundry, workshop, kitchen, stair, stall or planted court. Keep
# the reverse fronts of the same building available for deliveries.
STRINGS = {
    "promenade": (
        ("bay_garden", "bay_coffee", "bay_coffee", "notices"),
        ("bay_bench", "verge_herbs", "perch", "wheels"),
        ("verge_tea", "coffee", "bench", "recycler"),
        ("quay_reel", "drying", "flatcart", "crates"),
        ("garments", "bay_coffee", "pots"),
        ("gameboard", "bay_garden", "drying"),
    ),
    "business": (
        ("bay_garden", "bay_bench", "bay_garden"),
        ("bay_coffee", "bay_coffee", "bay_art"),
        ("bollard", "verge_terrace", "bench"),
        ("wheels", "perch", "bay_garden"),
        ("notices", "bay_bench", "wheels"),
    ),
    "freight": (
        ("quay_pumps", "cabinet", "haul", "pails"),
        ("flatcart", "bundles", "sacks", "return"),
        ("trolley", "bay_perch", "brazier", "cistern"),
        ("quay_reel", "service", "flatcart"),
        ("brazier", "gameboard", "wheels"),
    ),
    "foundry": (
        ("quay_pumps", "quay_reel", "cabinet", "pails"),
        ("service", "haul", "cistern"),
        ("trolley", "supper", "perch", "brazier"),
        ("bay_perch", "trolley", "quay_vanes"),
        ("gameboard", "airer", "doorstep"),
    ),
    "night": (
        ("trolley", "bay_supper", "bay_supper", "shrine"),
        ("bay_coffee", "bay_garden", "perch"),
        ("verge_tea", "supper", "supper", "return"),
        ("shrine", "bench", "verge_herbs", "brazier"),
        ("gameboard", "brazier", "cistern", "airer"),
        ("garments", "notices", "sacks"),
    ),
    "market": (
        ("trolley", "supper", "supper", "crates"),
        ("verge_tea", "bay_coffee", "perch"),
        ("shrine", "verge_stoop", "bench"),
        ("sacks", "crates", "trolley", "flatcart"),
        ("garments", "sacks", "notices", "return"),
        ("crates", "garments", "gameboard"),
    ),
    "residential": (
        ("verge_herbs", "bay_bench", "verge_stoop"),
        ("verge_terrace", "bench", "bay_garden"),
        ("airer", "doorstep", "pots"),
        ("bay_garden", "shrine", "perch", "verge_herbs"),
        ("gameboard", "pots", "cistern"),
        ("doorstep", "wheels", "airer", "recycler"),
        ("notices", "bench", "pots"),
    ),
}
DELIVERIES = (
    ("cabinet", "recycler", "cistern"),
    ("flatcart", "sacks", "bundles"),
    ("service", "airer", "pails"),
    ("haul", "bundles", "return"),
    ("cistern", "airer", "doorstep"),
)

# A block keeps few bins, buckets and machines. The first number is its
# floor allowance and the second is added per 1000 m2 of open ground.
BUDGET = {
    "pails": (1, 0.0),
    "service": (1, 0.25),
    "return": (1, 0.2),
    "recycler": (1, 0.3),
    "bollard": (1, 0.25),
    "bundles": (2, 0.4),
    "haul": (1, 0.4),
    "trolley": (2, 0.5),
    "shrine": (1, 0.3),
    "wheels": (1, 0.4),
    "cabinet": (1, 0.2),
    "cistern": (1, 0.4),
    "notices": (1, 0.2),
    "gameboard": (2, 0.4),
    "brazier": (1, 0.3),
    "airer": (2, 0.5),
    "doorstep": (2, 0.5),
    "drying": (1, 0.3),
    "crates": (2, 0.4),
    "sacks": (1, 0.4),
    "garments": (1, 0.4),
    "flatcart": (1, 0.4),
    "pots": (3, 0.8),
}
WORK = frozenset(("foundry", "freight"))
HOMES = ("pots", "doorstep", "airer", "cistern", "gameboard", "wheels", "pots")
SHOPS = ("crates", "sacks", "garments", "notices", "pots", "flatcart", "wheels")
YARDS = ("cabinet", "flatcart", "cistern", "brazier", "sacks", "wheels", "gameboard")
SHORE = ("drying", "crates", "pots", "notices", "flatcart", "gameboard", "wheels")
STANDINS = {
    "foundry": YARDS,
    "freight": YARDS,
    "promenade": SHORE,
    "market": SHOPS,
    "night": ("brazier", "gameboard", "airer", "sacks", "garments", "cistern", "pots"),
    "residential": HOMES,
    "business": ("pots", "wheels", "notices", "pots"),
}
PLAIN = frozenset(("pails", "bollard", "service", "return", "recycler", "bundles", "haul"))


def room_for(lot, role):
    """Is there still an allowance for this fitting on the block?"""
    if role not in BUDGET:
        return True
    base, more = BUDGET[role]
    if role == "pails" and lot.edition.family in ("business", "promenade"):
        return False
    scale = min(6.0, lot.plots[2].area / 1000.0)
    return sum(q.role == role for q in lot.seats()) < int(base + more * scale)


def vary(lot, role, *seed):
    """Swap a surplus bin, bucket or machine for something people use here."""
    keep = 0.62 if lot.edition.family in WORK else 0.40
    if role not in BUDGET or (
        room_for(lot, role)
        and (role not in PLAIN or unit((lot.id, *seed), role, "keep") < keep)
    ):
        return role
    options = [q for q in STANDINS[lot.edition.family] if room_for(lot, q)]
    if not options:
        return role if room_for(lot, role) else None
    return options[int(unit((lot.id, *seed), role, "swap") * len(options))]


OCCUPIED = frozenset(
    (
        "supper",
        "bench",
        "perch",
        "trolley",
        "shrine",
        "haul",
        "sculpture",
        "bay_supper",
        "bay_coffee",
        "bay_bench",
        "bay_perch",
        "quay_pumps",
        "quay_reel",
        *everyday.SLOTS,
    )
)
LOOSE = frozenset(
    ("bundles", "pails", "trolley", "return", "perch", "haul", "flatcart", "crates")
    + ("sacks", "airer", "gameboard", "brazier", "drying", "garments")
)
FIXED = frozenset(("trade", "kitchen", "yard", "home", "basin", "statue"))


def _companion(lot, item, index, role):
    role = vary(lot, role, item.group, index)
    if role is None:
        return
    size = modules.SIZES[item.role]
    other = modules.SIZES[role]
    seed = (lot.id, item.group, index)
    extent = (size.width + other.width) * 0.5
    for sign in (1.0, -1.0):
        gap = 0.22 + 0.68 * unit(seed, "interval") * lot.edition.mood.seediness
        skew = (
            0.0
            if role == "bollard"
            else (unit(seed, "skew") - 0.5) * (6.0 + lot.edition.mood.wear * 13.0)
        )
        y = (
            size.front
            - other.front
            + unit(seed, "behind")
            * max(0.03, size.back - other.back - size.front + other.front)
        )
        a = item.axis.subframe(sign * (extent + gap), y, skew)
        q = siting.offer(lot, a, role, "companion", item.group, visit=role in OCCUPIED)
        if q:
            return q


def _inherited(lot):
    """Do not collapse a small group of original homeside or workfront props
    to a single proxy. Carry all their angles and distances to another bay.
    """
    pool = [
        (r, a)
        for r, values in lot.stock.items()
        for key, a in values
        if r not in FIXED and r != "coffee"
    ]
    taken = set()
    for i, (role, a) in enumerate(pool):
        if i in taken:
            continue
        group = [(role, 0.0, 0.0, 0.0)]
        c, u = a.rotation
        taken.add(i)
        for j, (second, b) in enumerate(pool):
            if j in taken:
                continue
            dx, dy = b.x - a.x, b.y - a.y
            if hypot(dx, dy) > 6.2:
                continue
            x, y = c * dx + u * dy, -u * dx + c * dy
            if abs(y) > 1.65:
                continue
            angle = (b.angle - a.angle + 180.0) % 360.0 - 180.0
            if abs(angle) > 28.0:
                continue
            group.append((second, x, y, angle))
            taken.add(j)
        yield a, group


def frontage(lot, large):
    # Reuse the inherited street rhythm. The original reference anchors
    # are fairly rare. Rehang the intact short runs on parallel frontages.
    anchors = []
    for a in lot.road:
        for side in (0.0, 180.0):
            count = max(1, min(6, int(a.length / 6.2)))
            for j in range(count):
                x = a.length * ((j + 0.5) / count - 0.5)
                anchors.append(("street", a.axis.subframe(x, 0.0, side)))
    for a in lot.wall:
        if a.kind == "flank" and a.length < 4:
            continue
        if a.kind not in ("flank", "rear"):
            if a.length < 5.2:
                continue
            anchors.extend(
                ("porch", a.axis.subframe(x * a.length, 0.0)) for x in (-0.34, 0.34)
            )
        else:
            for j in range(max(1, int(a.length / 5.5))):
                anchors.append(
                    (
                        a.kind,
                        a.axis.subframe(
                            a.length * ((j + 0.5) / max(1, int(a.length / 5.5)) - 0.5),
                            0.0,
                        ),
                    )
                )
    return anchors


def _offset(kind, a, role, seed):
    q = modules.SIZES[role]
    if kind == "street":
        y = max(
            1.36 - q.front, 1.08 - q.aisle if role in OCCUPIED else 0.0
        ) + 0.86 * unit(seed, "setback")
    else:
        y = -q.back - 0.25 - 0.44 * unit(seed, "cladding")
    return a.subframe(0.0, y)


def transplant(lot, anchors, number):
    stock = list(_inherited(lot))
    reused = []
    for i, (a, recipe) in enumerate(stock):
        recipe = [
            (q, *pose)
            for n, (role, *pose) in enumerate(recipe)
            if (q := vary(lot, role, number, i, n)) is not None
        ]
        if not recipe or len(recipe) > 1 and recipe[0][1:] != (0.0, 0.0, 0.0):
            continue
        # Keep the actual inherited placement when space permits. Other
        # rigid moves are permitted, but nonuniform scaling never is.
        root = recipe[0][0]
        poses = [(a, "exact")]
        if len(recipe) > 1:

            def rank(h):
                kind, b = h
                theta = abs((a.angle - b.angle + 180.0) % 360.0 - 180.0)
                return hypot(b.x - a.x, b.y - a.y) + theta * 0.16

            poses.extend(
                (_offset(kind, b, root, (number, i)), "transplant")
                for kind, b in sorted(anchors, key=rank)[:26]
            )
        for c, src in poses:
            # Commit a copied run as one piece, or let the independent
            # shopfront program handle this bay instead.
            busy = lot._picked, lot._paths, lot._rows, lot._front
            lengths = list(map(len, busy))
            visits = lot.visits
            group = number + i
            copy = []
            for role, x, y, yaw in recipe:
                if not room_for(lot, role):
                    continue
                setting = siting.offer(
                    lot, c.subframe(x, y, yaw), role, src, group, visit=role in OCCUPIED
                )
                if setting is None:
                    break
                copy.append(setting)
            if copy and len(copy) + 1 >= len(recipe):
                reused += copy
                break
            for rows, k in zip(busy, lengths, strict=True):
                del rows[k:]
            lot.visits = visits
    return reused


def _row(lot, kind, a, choices, number):
    seed = lot.id, number
    for n, role in enumerate(choices):
        role = vary(lot, role, number, n)
        if role is None:
            continue
        q = _offset(kind, a, role, seed)
        # Keep a hard register on clean arcades. Street traders in informal
        # districts borrow more of the return edge.
        if role in LOOSE:
            angle = (unit(seed, "angle") - 0.5) * (
                6.0 + lot.edition.mood.seediness * 24.0
            )
            q = q.subframe(0.0, 0.0, angle)
        root = siting.offer(lot, q, role, kind, number, visit=role in OCCUPIED)
        if root is None:
            continue
        yield root
        latest = root
        for j in range(1, len(choices)):
            other = choices[(n + j) % len(choices)]
            if item := _companion(lot, latest, j, other):
                latest = item
                yield item
            elif j > 1:
                break
        break


def dress(lot, large):
    anchors = frontage(lot, large)
    copied = transplant(lot, anchors, 128)
    e = lot.edition
    m = e.mood
    profile = e.profile
    library = STRINGS[e.family]
    seed = e.source, e.profile.trade
    anchors.sort(
        key=lambda pair: (
            unit(seed, pair[1].x, pair[1].y)
            + (
                0.39
                if pair[0] in ("rear", "flank")
                else 0.17
                if pair[0] == "porch"
                else 0.0
            )
        )
    )
    area = lot.plots[2].area
    cells = max(
        4, min(68, int((area / 198.0 + len(lot.wall) * 0.038) * (m.activity + 0.60)))
    )
    # Arrange groups in the service shadow of actual tenants first. Repeated
    # landlord fittings can be set down independently of a counter's hours.
    for j, item in enumerate(large):
        secondary = {
            "home": ("doorstep", "pots", "airer", "gameboard")
            if "repair" not in item.key
            else ("doorstep", "cabinet", "airer"),
            "statue": ("bay_bench", "bay_garden", "perch"),
            "basin": ("gameboard", "bay_garden", "verge_herbs"),
            "trade": ("supper", "crates", "sacks", "perch"),
            "kitchen": ("supper", "supper", "perch", "crates"),
            "yard": ("quay_reel", "flatcart", "brazier", "bundles"),
        }[item.role]
        for k, role in enumerate(secondary):
            if _companion(lot, item, k, role) and k > 0:
                break
    groups = 0
    crowd = Counter()
    for number, (kind, a) in enumerate(anchors):
        if groups >= cells:
            break
        back = kind in ("rear", "flank")
        recipe = (
            DELIVERIES
            if back and unit(seed, number, "service") < 0.24 + 0.69 * m.seediness
            else library
        )
        at = int(len(recipe) * unit(seed, number, "window"))
        options = recipe[at]
        if kind == "porch":
            options = (
                ("verge_herbs", "bay_garden", "bench", "pots")
                if m.wealth > 0.53
                else ("verge_stoop", "doorstep", "airer", "pots")
            )
        if crowd[options] > 2 and len(recipe) > 1:
            options = recipe[(at + 1) % len(recipe)]
        done = list(_row(lot, kind, a, options, 1024 + number))
        if done:
            groups += 1
            crowd[options] += 1
    return lot.seats()
