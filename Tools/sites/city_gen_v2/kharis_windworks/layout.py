"""Street curation and deterministic variation for Mos Karris.

Use actual frontages, trades, dome rings and public arch piers. Seats include
the original local transforms. The plan owns no walk links or interior slots.
"""
from __future__ import annotations

from collections import Counter
from hashlib import blake2b

import numpy as np

from ..kharis_craft import homes, survey
from ..medina_routes import adobe_houses
from .clay import turn
from .clearance import Index, Street


GATE = "fs_courtyard_arch_8m"
ROOF = "fs_roof_dome_4m"
DOOR = "fs_wall_arch_door_4m"
WALL = "fs_wall_adobe_4m"
PANE = "fs_wall_window_shutter_4m"
RAIL = "mk_safety_rail_4m"
CART = "mkst_street_food_synth_cart_3m"
STALL = "fs_market_stall_4m"

FITTINGS = {
    GATE: ("vent", "fired"),
    RAIL: ("turn",),
    CART: ("synth",),
    STALL: ("cord",),
    ROOF: ("gale", "coil", "veil"),
    DOOR: ("tidal", "sand"),
    WALL: ("cooler", "reeds"),
    PANE: ("dawn", "loop", "impeller", "sail", "blue_sail", "lath"),
}

# Art direction at the caravan gate, old weaver street, high bridge and
# Water Guild overlook. These surveyed addresses still pass every clearance
# check. An occupied seat is left alone, even at a landmark.
LANDMARKS = {
    1579: (("fired", 1, 0), ("fired", -1, 0)),
    2185: (("dawn", 0, 0), ("impeller", 0, 0)),
    2221: (("loop", 0, 0), ("impeller", 0, 0)),
    2271: (("cooler", 0, 0),),
    2239: (("reeds", 0, 0),),
    2740: (("sand", 0, 0),),
    2741: (("lath", 0, 0), ("dawn", 0, 0), ("impeller", 0, 0)),
    2793: (("tidal", 0, 0),),
    2794: (("loop", 0, 0), ("impeller", 0, 0)),
    2799: (("veil", 0, 1),),
    2950: (("tidal", 0, 0),),
    2951: (("blue_sail", 0, 0), ("loop", 0, 0), ("impeller", 0, 0)),
    2957: (("coil", 0, 1),),
    3004: (("dawn", 0, 0), ("impeller", 0, 0)),
    3009: (("veil", 0, 1),),
    3087: (("veil", 0, 1),),
    3141: (("gale", 0, 1),),
}

WATER = {"water_trade", "tea_room", "domed_tea_house", "diner", "clinic"}
SHADE = WATER | {"spice_shop", "dry_goods_market", "noodle_bar", "book_shop"}
WORK = {"repair_workshop", "signal_shop", "salvage_shop", "courier_office", "dispatch"}


def ticket(i, lane):
    """Independent decisions per property survive reordering and rejected seats."""
    key = f"medina.202612.windworks.{i}.{lane}".encode("ascii")
    return int.from_bytes(blake2b(key, digest_size=4).digest(), "little")/2**32


def _fronts(scene, units):
    owners = {h.key:h.trade for h in units}
    seen, high = {}, {}
    for h in adobe_houses(scene):
        role = owners.get(h.index, "")
        for i in h.walls:
            seen[i] = role
            r = scene["instances"][i]
            high[tuple(r[2:4])+tuple(r[5:6])] = (r[4], role)
    # Upper courses inherit the trade only when they line up with an
    # audited street wall, with its known outward-facing orientation.
    for i, r in enumerate(scene["instances"]):
        if i not in seen:
            seat = high.get(tuple(r[2:4])+tuple(r[5:6]))
            if seat and r[4] > seat[0]+3.3:
                seen[i] = seat[1]
    return seen


def _style(i, host, trade, row, district):
    """Choose fittings by use. The civic palette is cooler than the yards."""
    ink = ticket(i, "ink")
    cool = "medina" in district or "oasis" in district
    if host == DOOR:
        if ticket(i, "tiles") < (.45 if trade in WATER else .31 if trade else .125):
            yield ("tidal" if ink < (.7 if cool else .32) else "sand"), 0, 0
    elif host == WALL:
        if ticket(i, "niche") < (.142 if trade in WATER else .079 if trade else .021):
            yield ("cooler" if ink < (.82 if trade in WATER else .37) else "reeds"), 0, 0
    elif host == PANE:
        if ticket(i, "shade") < (.392 if trade in SHADE else .195 if trade else .076):
            cloth = "blue_sail" if ink < (.67 if cool else .25) else "sail"
            yield ("lath" if trade in WORK or ticket(i, "slats") < .28 else cloth), 0, 0
        if ticket(i, "bars") < (.77 if trade else .36):
            yield ("loop" if ticket(i, "draw") < .42 else "dawn"), 0, 0
        if ticket(i, "fan") < (.9 if trade in WORK else .64 if trade else .32):
            yield "impeller", 0, 0
    elif host == ROOF:
        if ticket(i, "air") < (.234 if cool else .162):
            piece = "gale" if ink < .235 else "coil" if ink < .615 else "veil"
            # Faces follow the four true hips of a turned roof casting.
            yaw = int(ticket(i, "wind")*4)
            yield piece, 0, yaw
    elif host == CART:
        yield "synth", 0, 0
    elif host == STALL:
        if ticket(i, "souk") < .61 or i == 1627:
            yield "cord", 0, 0
    elif host == RAIL:
        # The source mesh is already calibrated in Y and Z in the recipe.
        # Do not use a uniform scale where the game clamps an oversize rail.
        if len(row)==6 or row[8] <= 1.05:
            yield "turn", 0, 0
    elif host == GATE:
        scale = row[8] if len(row) == 9 else 1.
        if scale >= .835 and ticket(i, "gate") < (.68 if scale >= 1. else .27):
            side = -1 if ink < .5 else 1
            kit = "fired" if ticket(i, "short") < .28 else "vent"
            face = 2 if ticket(i, "front") < .5 else 0
            yield kit, side, face
            if ticket(i, "pair") < .52:
                yield kit, -side, face


def mount(i, row, name, side, quarters):
    if len(row) not in (6, 9) or (len(row) == 9 and (row[6] or row[7])):
        raise ValueError(f"Expected upright host at {i}")
    scale = row[8] if len(row) == 9 else 1.
    position = np.asarray(row[2:5])+turn(row[5]) @ [side*3.375*scale, 0., 0.]
    return i, name, (*position.round(6).tolist(), round((row[5]+90*quarters)%360., 6)), scale


def _proposals():
    base, _, catalog = homes.catalog()
    fronts = _fronts(base, catalog)
    centre = np.asarray([d["centre"][:2] for d in base["districts"]])
    mod = survey.street()
    ids, rows = mod["block_part_ids"], mod["instances"]
    for i in sorted(LANDMARKS):
        if all(name in FITTINGS.get(ids[rows[i][0]], ()) for name, _, _ in LANDMARKS[i]):
            for cut in LANDMARKS[i]:
                yield mount(i, rows[i], *cut)
    ids_at = [i for i, r in enumerate(rows) if i not in LANDMARKS and ids[r[0]] in FITTINGS]
    for i in sorted(ids_at, key=lambda j:ticket(j, "order")):
        row, host = rows[i], ids[rows[i][0]]
        if host in (WALL, DOOR, PANE) and i not in fronts:
            continue
        district = int(np.argmin(np.sum((centre-row[2:4])**2, axis=1)))
        for cut in _style(i, host, fronts.get(i, ""), row, base["districts"][district]["id"]):
            yield mount(i, row, *cut)


def _spacing(name):
    # Keep a patchwork of plain and fitted roofs. Do not repeat the same
    # awning end to end or turn every alcove along a wall into pipework.
    if name in FITTINGS[ROOF]:
        return "roof", 12.6
    if name in FITTINGS[WALL]:
        return "niche", 4.25
    if name in FITTINGS[DOOR]:
        return "door", 7.8
    if name in ("sail", "blue_sail", "lath"):
        return "awning", 6.2
    return "", 0.


def resolve(directory, names, report=None):
    street = Street(directory, names)
    spaces = Index()
    proposed, rejects = Counter(), Counter()
    kept, landmarks = [], []
    for candidate in _proposals():
        i, name, pose, _ = candidate
        proposed[name] += 1
        centre = np.asarray(pose[:3])
        kind, radius = _spacing(name)
        if radius and i not in LANDMARKS:
            query = spaces.find(centre-radius, centre+radius)
            if any(_spacing(kept[j][1])[0] == kind and
                   np.linalg.norm(centre-kept[j][2][:3]) < radius for j in query):
                rejects["spacing"] += 1
                continue
        reason = street.consider(candidate)
        if reason:
            rejects[reason.split()[-1]] += 1
            if i in LANDMARKS:
                landmarks.append((i, name, reason))
            continue
        if radius:
            spaces.add(len(kept), centre, centre)
        kept.append(candidate)
    if report is not None:
        report.update(attempts=proposed, placed=Counter(q[1] for q in kept), declined=rejects,
                      occupied=landmarks, tested_envelopes=len(street.routes), seats=len(kept))
    return sorted(kept)
