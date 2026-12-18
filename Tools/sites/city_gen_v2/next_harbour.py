"""Choose physical waterfront moorings and match the three existing skyport pads."""

from __future__ import annotations

import math

from .capitol_walk import BRIDGE
from .city_profile import meridian_shore_y
from .geom2d import OBB2D
from .next_routes import blocked, transform, turn


def berth_sites(geometry, scene, count):
    offers = []
    for chunk in geometry["chunks"]:
        for quay in chunk["quay_walls"]:
            a, b = quay["p0"], quay["p1"]
            x, y, z = origin = [round((u + v) * .5, 3) for u, v in zip(a, b)]
            ix, iy = quay["inward_n"]
            yaw = round(math.degrees(math.atan2(-ix, iy)), 3)
            if y - meridian_shore_y(x) > 48 or iy < .27 or math.dist(a, b) < 16:
                continue
            if blocked(scene, OBB2D.create(x, y, 2.6, 6, yaw), z + .2, z + 3.8):
                continue
            offers.append((x, chunk, quay, origin, yaw))

    docks = []
    # Space the pads along the waterfront. The first faces the Capitol
    # promenade. Broad decks are clear even for the player ship and ramp.
    itinerary = [
        (85, "Crown Quay", 64), (-1540, "West Exchange", 46), (1230, "East Foundry", 56),
        (-690, "Spice Pier", 44), (-2700, "Admiralty", 52), (2180, "Ore Terminal", 56),
        (-2150, "Blue Yard", 44), (-3220, "Outer Reach", 44), (3450, "Customs", 52),
        (450, "Grand Hotel", 46), (1770, "Machine Hall", 52), (-355, "Parliament", 44),
    ]
    for target, label, size in itinerary:
        if len(docks) == count:
            break
        apron = size * .5 + 10.
        for _, chunk, quay, origin, yaw in sorted(offers, key=lambda v: abs(v[0] - target)):
            center = transform(origin, yaw, [0, -apron - 35., 2.75 if not docks else .55])
            if any(math.dist(center, dock["centre"]) < 180 for dock in docks):
                continue
            clear = OBB2D.create(*center[:2], apron + 4., apron + 4., yaw)
            if blocked(scene, clear, center[2] - 2., center[2] + 250.):
                continue
            if any(y > meridian_shore_y(x) - 2 for x, y in clear.corners()):
                continue
            neck = transform(origin, yaw, [0., -17., 0.])
            if blocked(scene, OBB2D.create(*neck[:2], 7., 17., yaw), center[2]-.5, center[2] + 10):
                continue
            number = len(docks) + 1
            dock = {"number": number, "label": label, "size": size, "centre": center,
                    "origin": origin, "yaw_deg": yaw}
            quay.update(has_dock_landing=False, apron_mouth_m=11.5)
            chunk.setdefault("berths", []).append(dock)
            docks.append(dock)
            break
    if len(docks) < count:
        raise ValueError(f"Only {len(docks)} clear waterfront berths, need {count}")
    return docks


def pad(label, center, yaw, size):
    nose = [round(v, 6) for v in (*turn(0., -1., yaw), 0.)]
    return {"name": label, "centre": center, "nose": nose, "size_m": [size, size],
            "clear_height_m": 250., "checked_clear": True,
            "ramp_foot": transform(center, yaw, [0., 9., 0.])}


def ground_port(site):
    """Keep the source apron above the rising boulevard and its deck lights visible."""
    block = site["block_part_ids"].index("mc6_unified_skyport_apron_180m")
    index, row = next((i, r) for i, r in enumerate(site["instances"]) if r[0] == block)
    row[4] = round(row[4] + .53, 3)
    return index, row


def build_harbour(site, geometry, scene, port):
    index, row = port
    origin, yaw = row[2:5], row[5]
    port_pads = []
    for x, y, size, name in [(-56, -26, 30., "West"), (0., -28., 34., "Central"), (56., -26., 30., "East")]:
        center = transform(origin, yaw, [x, y, .18])
        clear = OBB2D.create(*center[:2], size*.5, size*.5, yaw)
        if not blocked(scene, clear, center[2] + .15, center[2] + 250., index):
            port_pads.append(pad("Skyport " + name, center, yaw, size))
    docks = berth_sites(geometry, scene, 12 - len(port_pads))
    pads = [pad(f'{d["number"]:02d} {d["label"]}', d["centre"], d["yaw_deg"], d["size"]) for d in docks]
    site["pads"] = site["landing_pads"] = pads + port_pads
    return docks


def crown_quay(site, geometry, profile, scene, dock, kit):
    """A short-stay waterfront district attached directly to the arrival pier.

    Two market walks branch from the apron. One side looks across the water,
    the other faces inland. Both lead back to the original curving seawall.
    Size the frontages from the surveyed mesh bounds, preserving a clear aisle
    to every portal and two unobstructed pedestrian spines on each quay.
    """
    import json
    from .shopfront_layout import layout
    from types import SimpleNamespace
    from .next_routes import SURVEY
    from .next_interiors import LABELS, WARM, archetype

    catalogue = json.loads(SURVEY.read_text())
    parts = {LABELS[archetype(k)]: k for k in catalogue if "_interior_" in k}
    origin, yaw = dock["centre"], dock["yaw_deg"]
    chunk = next(c for c in geometry["chunks"] if dock in c.get("berths", []))
    table = {p: i for i, p in enumerate(site["block_part_ids"])}
    venues = []

    def at(x, y, z=.08):
        return transform(origin, yaw, (x, y, z))

    def emit(pid, xyz, heading):
        spec = profile.assets[pid]
        row = [table[pid], site["palette_names"].index(spec.palette), *xyz, round(heading % 360., 3)]
        site["instances"].append(row)
        return row

    menu = [
        (-1, [("BAKERY", "BAZAAR", "LOBBY", "EXCHANGE"), ("CANTINA", "HOTEL", "ARCHIVE", "GUILD")]),
        (1, [("CUSTOMS", "MARKET", "REPAIR", "DINER"), ("CLINIC", "LOUNGE", "SUITES", "PRECINCT")]),
    ]
    for side, rows in menu:
        # Place each wing on the clear seaward side of an existing quay
        # segment. Only the continuous market shelf requires new ground.
        goal = at(side*136, 75)
        quays = [q for c in geometry["chunks"] for q in c["quay_walls"]
                 if not q.get("apron_mouth_m") and math.dist(q["p0"], q["p1"]) > 15]
        def center(q):
            return [round((u+v)*.5, 3) for u, v in zip(q["p0"], q["p1"])]
        quay = min(quays, key=lambda q: math.dist(center(q), goal))
        bridge_end = center(quay)
        clear = OBB2D.create(*at(side*95, 24)[:2], 54., 33., yaw)
        if math.dist(bridge_end, goal) > 12 or blocked(scene, clear, origin[2]-.3, origin[2]+45.):
            continue
        if side < 0:
            bridge_end = BRIDGE.copy()
        quay.update(has_dock_landing=False, apron_mouth_m=8.6)
        market = dict(origin=origin, yaw_deg=yaw, side=side, bridge_end=bridge_end, shops=[])
        chunk.setdefault("markets", []).append(market)
        for ri, labels in enumerate(rows):
            cursor = 43.25
            direction = 1 if ri else -1
            heading = yaw if ri else yaw + 180.
            for i, label in enumerate(labels):
                pid = parts[label]
                info = catalogue[pid]
                lo, hi = info["bounds_min"], info["bounds_max"]
                half = max(abs(lo[0]), abs(hi[0]))
                x = side * (cursor + half)
                cursor += 2*half + (2.5, 2.4, 2.1, 2.)[i]
                # The irregular awning line frames wider pockets at restaurants.
                inset = 8.7 + (1.5 if label in WARM else .25) + .6*((i + ri) % 2)
                inset = min(inset, (29.6 if ri else 32.5) + lo[1] - hi[1])
                y = 25. + direction*(inset-lo[1])
                if cursor > 139. or y + direction*hi[1] > 55. or y + direction*hi[1] < -8.:
                    raise ValueError(f"Market frontage {label} out of the reserved shelf")
                row = emit(pid, at(x, y, .116), heading)
                entry = info["entries"][0]
                ax = entry["approach_x"]
                px = x + direction*ax
                front = transform(row[2:5], heading, (ax, entry["pos"][1], 0.))
                foyer = at(px, 25. + direction*(inset-1.3))
                aisle = at(px, 25. + direction*1.6)
                turnoff = at(side*136, 25. + direction*1.6)
                path = [front, foyer, aisle, turnoff, at(side*136, 56), bridge_end]
                number = len(site["instances"]) - 1
                b = SimpleNamespace(building_id=number, part_id=pid, district_id="crown_quay")
                venues.append((b, row, info, entry, path, round(sum(math.dist(a,b) for a,b in zip(path,path[1:])), 2)))
                sign = 1 if side == direction else -1
                code = ("W" if side < 0 else "E") + f"{len(market['shops'])+1:02d}"
                market["shops"].append({"label": label, "code": code, "center":[round(abs(x),3),round(y,3)],
                                        "front":round(abs(px),3),"depth":round(hi[1]-lo[1],3),
                                        "portal":[entry["width_m"],entry["height_m"],round(entry["pos"][1]-lo[1],3)],
                                        "width":round(half*2.,3),"height":round(hi[2]+.116,3),
                                        "rear":round(y+direction*hi[1],3),"inset":round(inset,3)})
                chunk.setdefault("markers", []).append({
                    "base": at(px+side*2.7, 25. + direction*(inset-.70)),
                    "label": label, "code": code, "yaw_deg": row[5],
                    "pointer": -sign, "warm": label in WARM,
                })
        layout(kit,market)
        emit("mkst_neighborhood_holo_map_kiosk_3m", at(side*142, 24.), yaw - side*90)
        emit("mktr_ticket_holo_kiosk_2m", at(side*142, 35.), yaw - side*90)
        for y in (10., 40.):
            emit("mkst_tree_grate_planter_bed_4m", at(side*143, y), yaw)
    if venues:
        site["districts"].append({"id": "crown_quay", "name": "Crown Quay Night Market",
                                  "center": origin[:2], "preferred_yaw_deg": yaw, "blocks": len(venues)//8,
                                  "alley_vibe": "civic_lantern"})
    site["counts"]["total_buildings"] += len(venues)
    site["counts"]["total_instances"] = len(site["instances"])
    return venues
