"""Survey the occupied city once and emit fixed, batchable hardware.

There is no run-time search. Reject clashes with placement phases before
and after this layer. A sign change never moves a shop to the next house.
"""

from __future__ import annotations

from collections import Counter
from hashlib import blake2b

import numpy as np

from ..kharis_craft import homes
from ..medina_routes import adobe_houses
from .survey import DECK, LAMP, Medina
from .stays import suspend

BAY = "fs_curved_bay_4m"
WALL = "fs_wall_adobe_4m"
BENCH = "mkf_civic_planter_bench_4m"
AWNING = "fs_awning_canopy_4m"
RAIL = "mk_safety_rail_4m"
FOOD = {"water_trade", "noodle_bar", "diner", "tea_room", "domed_tea_house", "spice_shop", "clinic"}
REPAIR = {"dispatch", "signal_shop", "repair_workshop", "salvage_shop", "courier_office"}


def ticket(i, key):
    seed = f"kharis.street:202612:{i}:{key}".encode("ascii")
    return int.from_bytes(blake2b(seed, digest_size=4).digest(), "little") / 2**32


def _places(s, key):
    return sorted(s.valid_anchors(key), key=lambda i: ticket(i, "order"))


def _fit(s, i, options, *, floorplate=False):
    for name in options:
        error = s.check(s.original(i, name), floorplate=floorplate)
        if not error:
            return True
        s.bad["blocked by " + error.split(" ")[-1]] += 1
    return False


def _near(s, i, radius, check):
    p = s.origin(i)
    for j in s.nearby(p - radius, p + radius):
        if check(s.key(j)) and np.linalg.norm(s.origin(j) - p) < radius:
            return True
    return False


def _market(s):
    """Existing posts stay upright. Pack the hem inboard on closely paired shades."""
    for i in _places(s, AWNING):
        close = i == 1626 or i == 1635
        if not close and (
            ticket(i, "hem") > 0.428 or _near(s, i, 5.15, {"madder", "lapis", "spill"}.__contains__)
        ):
            continue
        side = ticket(i, "side")
        if close or side < 0.78:
            _fit(s, i, ("lapis", "spill"))
        if close or side > 0.32:
            _fit(s, i, ("madder",))


def _gallery(s):
    # These belong only to exposed, railed highwalks, not bar floors.
    # Keep both castings below 20 mm, and leave the first step unchanged.
    landings = {2738: "lattice", 2791: "iris", 50685: "iris"}
    for i in sorted(s.valid_anchors(DECK), key=lambda j: (j not in landings, ticket(j, "deck"))):
        o = s.origin(i)
        rail = False
        for j in s.nearby(o - [4.17, 4.17, 0.29], o + [4.17, 4.17, 0.61]):
            if s.key(j) == RAIL and abs(s.origin(j)[2] - o[2]) < 0.33:
                rail = True
                break
        if not rail:
            continue
        if i in landings:
            pc = landings[i]
        else:
            v = ticket(i, "grate")
            if v > 0.55:
                continue
            pc = "iris" if v < 0.178 else "lattice"
            if _near(s, i, 7.97 if pc == "iris" else 5.91, lambda k: k == pc):
                continue
        _fit(s, i, (pc,), floorplate=True)
    for i in _places(s, BENCH):
        if i == 56070 or (ticket(i, "still") < 0.678 and not _near(s, i, 9.32, lambda k: k == "basin")):
            _fit(s, i, ("basin",))


def _posts(s):
    for i in _places(s, LAMP):
        if i in s.support:
            options = ("span", "pocket")
        else:
            paint = ticket(i, "glaze")
            if paint < 0.093:
                continue
            main = "harp" if paint < 0.489 else "vane"
            options = (main, "pocket")
        _fit(s, i, options)


def _frontages(s):
    """Find the trade working from each street-level shell, including gallery workshops."""
    scene, _, units = homes.catalog()
    trade = {h.key: h.trade for h in units}
    proposals = []
    for h in adobe_houses(scene):
        role = trade.get(h.index, "")
        yaw = s.pose(h.index)[5]
        for i in h.walls:
            pid = s.key(i)
            if pid not in (BAY, WALL) or i in s.locked or i in s.dressed:
                continue
            face = round((s.pose(i)[5] - yaw) % 360.0) % 360
            # Leave rear walls alone. A shopkeeper may still store things
            # along an exposed flank, particularly in the upper galleries.
            if face == 180:
                continue
            value = ticket(i, "use")
            if pid == BAY:
                pc = "cistern" if role in FOOD or ticket(i, "water") < 0.244 else "rain"
                parts = ("scuppers",) if value > 0.451 or i == 2259 else (pc, "scuppers")
                accept = 0.64 if role else 0.403
            else:
                if role in REPAIR:
                    parts = ("winding",)
                elif role in FOOD:
                    parts = ("spring",)
                elif role in {"home", "hostel_lobby"}:
                    parts = ("dyer",)
                else:
                    parts = (("dyer", "winding", "spring")[int(ticket(i, "stock") * 3.0)],)
                accept = (0.731 if role else 0.329) if face == 0 else (0.254 if role else 0.059)
            landmark = i in {2259, 2727, 2744, 2227}
            if landmark or value < accept:
                proposals.append((not landmark, face != 0, ticket(i, "shop"), i, parts, h.index))
    return sorted(proposals)


def _houses(s):
    stocked = set()
    for ordinary, _, _, i, parts, unit in _frontages(s):
        if s.key(i) == BAY:
            if ordinary and _near(s, i, 8.02, {"rain", "cistern", "scuppers"}.__contains__):
                continue
        elif ordinary:
            if unit in stocked:
                continue
            if _near(s, i, 6.731, {"dyer", "winding", "spring", "kw01_cooler", "kw01_reeds"}.__contains__):
                continue
        if _fit(s, i, parts) and s.key(i) == WALL:
            stocked.add(unit)


def fit(s, report=None):
    contacts = suspend(s)
    _market(s)
    _gallery(s)
    _posts(s)
    _houses(s)
    if report is not None:
        report.update(
            suspension=contacts,
            tested_envelopes=s.queries,
            reserved_volumes=len(s.volumes),
            tested_city_rows=s.first,
            fittings=dict(sorted(Counter(m.name for m in s.used).items())),
            rejected=dict(sorted(s.bad.items())),
        )
    return s.used


def resolve(directory, names, report=None):
    return fit(Medina(directory, names), report)
