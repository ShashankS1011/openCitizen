"""Gameplay anchors, personnel, lighting and pedestrian circulation for NEXT."""

from __future__ import annotations

from collections import defaultdict
import math

from .capitol_walk import BRIDGE, LEVEL
from .coastal_service import public_piers
from .geom2d import OBB2D
from .next_interiors import archetype, LABELS
from .next_routes import blocked, transform, turn
from .street_surface import lerp
from .sidewalk_walks import clear_intervals, sidewalk_walks


def forward(yaw):
    return [round(a, 5) for a in (*turn(1., 0., yaw), 0.)]


def look(at, target):
    direction = [b-a for a, b in zip(at, target)]
    length = math.hypot(*direction)
    return [round(v/length, 5) for v in direction]


def anchor(at, facing, note):
    return {"point": list(at), "facing": list(facing), "note": note}


def _return_walk(label, points):
    # ASpaceSite treats every path as a loop. Follow the doglegs back
    # instead of allowing a closing diagonal through the buildings.
    if len(points) == 2:
        points = [points[0], list(lerp(*points, .5)), points[1]]
    return {"name": label, "closed": True, "points": points + points[-2:0:-1]}


# Floor-space survey of each shop at Crown Quay. The reserved counter
# positions stay clear of doors, fixtures and smart-object destinations.
COUNTERS = {
    "BAKERY":   ("bartender",    -2.,    4.5,  -84.),
    "BAZAAR":   ("merchant",      1.5,   3.,  -110.),
    "LOBBY":    ("traveller",     1.5,   2.,  -132.),
    "EXCHANGE": ("trader",       -2.,    4.25, -65.),
    "CANTINA":  ("bartender",    -2.,    4.5,  -87.),
    "HOTEL":    ("merchant",     -2.,    4.5,  -68.),
    "ARCHIVE":  ("worker",       -1.25,  2.25, -62.),
    "GUILD":    ("officer",       3.75, -1.,  -146.),
    "CUSTOMS":  ("officer",       1.5,   2.,  -114.),
    "MARKET":   ("trader",       -1.5,   2.,   -65.),
    "REPAIR":   ("mechanic",      3.75, -1.,  -154.),
    "DINER":    ("worker",       -2.,    4.5,  -68.),
    "CLINIC":   ("medbay_medic", -1.25,  2.,    26.),
    "LOUNGE":   ("bartender",    -2.,    4.75, -62.),
    "SUITES":   ("merchant",      1.5,   2.,  -113.),
    "PRECINCT": ("guard",        -1.75,  2.5,  -53.),
}
VISITORS = {"BAKERY":("traveller",-2.75,-1.5,84.), "CLINIC":("pilot",3.75,-1.,139.)}


def _embassy_walks(appoint, lamp, hero_walks, spots):
    spots["capitol_stairs"] = anchor([76.1,273.5,LEVEL], look([76.1,273.5,LEVEL], [32.32,345.,23.]),
                                      "Parliament steps and the tideway")
    spots["capitol_balcony"] = anchor([38.,292.,5.712], forward(-30.), "The public terrace")
    for x, high in ((32.32,5.712), (75.4,5.52)):
        points = [BRIDGE, [70.42,274.3,LEVEL], [x,275.3,LEVEL], [x,279.53,LEVEL]]
        for i in range(12):
            points.append([x,round(279.53+(287.52-279.53)*(i+.5)/12.,3),
                           round(LEVEL+(high-LEVEL)*(i+1)/12.,3)])
        points.append([x,292.7,high])
        hero_walks.append(_return_walk("parliament_steps" if x<44. else "chamber_walk",points))
        appoint("guard", [x-3.8,289.13,high], -68., "Parliament terrace")
        lamp([x,285.,high+2.4], "ceremonial_stair")
    appoint("officer", [43.73,277.7,LEVEL], -147., "Harbour watch")
    appoint("traveller", [61.,277.84,LEVEL], 129., "Capitol walk")
    appoint("meridian_citizen_a", [62.32,278.,LEVEL], -156., "Capitol walk")


def activate(site, geometry, venues, scene, roads, docks):
    staff = []
    quay_personnel = []
    walks = []
    lights = []
    spots = {}
    hero_walks = []
    anchors = site["showcase_anchors"]

    def appoint(role, point, heading, label):
        staff.append(dict(anchor(point, forward(heading), label), role=role, pose="stand"))

    def lamp(point, kind, warm=True):
        lights.append({"kind": kind, "point": point, "colour": [1., .78, .54] if warm else [.68, .86, 1.],
                       "lumens_suggested": 16000 if warm else 20000, "radius_m": 16.})

    for dock in docks:
        origin, yaw, size = dock["centre"], dock["yaw_deg"], dock["size"]
        number = dock["number"]
        half = size * .5 + 10.
        rise = round(origin[2]-dock["origin"][2],3)
        def slope(t):
            return -rise*t/35.

        def at(x, y, h=0.):
            return transform(origin, yaw, (x, y, h))

        # Stay off the landing square. One short route joins each terminal
        # to the pedestrian quay via the causeway and its open parapet.
        route = [at(-size*.5-2., 0.), at(-size*.5-2., half-6.), at(0., half-6.),
                 at(0., half+.1), at(0., half+14., slope(14.)), at(0., half+28., slope(28.)),
                 dock["origin"], at(0., half+39., -rise)]
        hero_walks.append(_return_walk(f"pier_{number}", route))
        appoint("dock_master" if number == 1 else "worker", at(-2.95, half-2.), yaw-55., dock["label"])
        appoint("mechanic", at(-size*.5-3.4, 1.1), yaw-30., dock["label"])
        lamp(at(0., half+27., 3.84+slope(27.)), "causeway")
        lamp(at(0., half+32., 3.84+slope(32.)), "causeway", False)
        for sign in (-1., 1.):
            lamp(at(sign*(half-3.), half-10., 3.8), "apron_lamp", False)
        if number != 1:
            continue
        spots["arrivals"] = anchor(at(-14., half-8.), forward(yaw+147.), "Crown Quay arrivals")
        spots["scifi_grand_promenade"] = anchor(at(-43.1, 25., .10), forward(yaw+182.), "West market walk")
        spots["next_customs"] = anchor(at(52., 26., .10), forward(yaw+4.), "East market and customs")
        spots["capitol_plaza"] = anchor(at(0., half+18., slope(18.)), look(at(0., half+18., slope(18.)), [32.5, 343.38, 21.]), "Capitol from the causeway")
        for side in (-1., 1.):
            main = [at(side*x, 25., .1 if x >= 42 else 0.) for x in (34., 40., 44., 58., 80., 106., 129., 136.)]
            hero_walks.append(_return_walk("arrivals_to_west" if side < 0 else "arrivals_to_east", main))
        for sign in (-1.,1.):
            lamp(at(sign*30.65,-38.8,8.1), "approach_beacon", False)
            lamp(at(sign*40.7,19.3,4.42), "pier_guide")
            for x in (52.,97.,137.):
                lamp(at(sign*x,-7.2,4.24), "ferry_walk", x!=97.)
        quay_personnel.append(("mechanic",at(35.44,-24.09),yaw+13.,"Tug crew"))
        quay_personnel.append(("worker",[158.39,280.34,LEVEL],37.,"Civic grounds crew"))
        spots["quay_patisserie"] = anchor(at(-50.4,25.4,.1), forward(yaw-97.), "The morning pastry counter")
        spots["quay_balcony"] = anchor(at(-137.,-6.44,.08), forward(yaw+3.), "The sea arcade")
        site["approach"] = anchor(at(40., -1700., 340.), look(at(40., -1700., 340.), origin),
                                   "Crown Quay approach across Crescent Bay")

    count_by_district = defaultdict(int)
    for b, row, survey, entry, path, distance in venues:
        label = LABELS[archetype(b.part_id)]
        origin, yaw = row[2:5], row[5]
        district = b.district_id
        if district == "crown_quay":
            roles = {"CLINIC": "medbay_medic", "BAKERY": "bartender", "CANTINA": "bartender",
                     "CUSTOMS": "guard", "REPAIR": "mechanic", "BAZAAR": "trader", "MARKET": "trader",
                     "EXCHANGE": "smuggler", "GUILD": "guard", "PRECINCT": "officer", "LOUNGE": "pilot",
                     "DINER": "worker", "HOTEL": "traveller"}
            p = lerp(path[1], path[2], .66)
            # The pavement greeter and the streamed counter worker have
            # distinct locations, orientation, and persistent IDs.
            point = transform(p, yaw, (-1.6, 0., 0.))
            appoint(roles.get(label, "traveller"), point, yaw-36., f"Crown Quay {label.title()}")
            hero_walks.append(_return_walk(f"quay_{label.lower()}", path[:3]))
            reserved = [COUNTERS[label]]
            if label in VISITORS:
                reserved.append(VISITORS[label])
            for i,(role,x,y,angle) in enumerate(reserved):
                note = "visitor" if i else "staff"
                quay_personnel.append((role, transform(origin, yaw, (x,y,.008)),
                                         yaw+angle, f"Crown Quay {label.title()} {note}"))
            if label == "BAKERY":
                spots["next_cafe"] = anchor(transform(origin, yaw, [2.8, -4.8, .012]),
                                            forward(yaw+129.), "Crown Quay bakery")
            if label == "CLINIC":
                spots["medbay"] = anchor(transform(origin, yaw, [0., -5.2, .012]), forward(yaw+90.), "Quayside clinic")
            if label == "SUITES":
                spots["hab_lobby"] = anchor(transform(origin, yaw, [0., -4.3, .012]), forward(yaw+119.), "Serviced apartments")
            if label == "BAZAAR":
                spots["next_bazaar"] = anchor(transform(origin, yaw, [1.5, -7.8, .012]), forward(yaw+66.), "Exchange hall")
            continue
        if district == "transit":
            hero_walks.append(_return_walk(f"interchange_{b.building_id}", path))
            if label == "METRO" and "grand_transit_concourse" not in spots:
                # path[1] is the upper stair edge. Leave a full standing
                # capsule plus 20 cm on the flat station landing.
                landing = transform(path[1], yaw, (0., .54, 0.))
                spots["grand_transit_concourse"] = anchor(landing, forward(yaw+90.), "Tram station entrance")
            continue
        staffed = ("_interior_" in b.part_id and distance < 32 and count_by_district[district] < 6
                   and len(staff) < 116)
        if staffed:
            p = path[1]
            if not blocked(scene, OBB2D.create(*p[:2], .47, .47, yaw), p[2]+.3, p[2]+2.):
                role = {"CLINIC": "medbay_medic", "MARKET": "trader", "CANTINA": "bartender",
                        "BAZAAR": "merchant", "REPAIR": "mechanic", "PRECINCT": "guard",
                        "GUILD": "guard", "EXCHANGE": "smuggler"}.get(label, "traveller")
                appoint(role, p, yaw-90., label.title())
                count_by_district[district] += 1
        if staffed or (distance < 95 and ("_interior_" in b.part_id or b.building_id % 6 == 0)):
            owner = b.building_id + len(geometry["chunks"])
            if all(list(clear_intervals(scene, a, q, .40, owner)) == [(0., 1.)]
                   for a, q in zip(path, path[1:])):
                walks.append(_return_walk(f"venue_{b.building_id}", path))

    for chunk in geometry["chunks"]:
        for m in chunk.get("markets", []):
            side = m["side"]
            def mp(x, y):
                return transform(m["origin"], m["yaw_deg"], (side*x, y, .1 if x>=42. else 0.))
            hero_walks.append(_return_walk("waterfront_gallery" if side<0 else "eastern_gallery",
                                           [mp(136, 25), mp(134, 12), mp(134, -7.18), mp(108, -7.18),
                                            mp(88, -7.18), mp(62, -7.18), mp(45, -7.18),
                                            mp(42,-6.914), mp(37.5,-6.914)]))
            quay_personnel.append(("traveller",mp(112.5,-5.558),m["yaw_deg"]-79.,"Salt walk"))
            quay_personnel.append(("merchant",mp(46.27 if side<0 else 78.2,-5.32),m["yaw_deg"]-103.,"Bay trader"))
            hero_walks.append(_return_walk("quay_to_seawall", [mp(136, 25), mp(136, 42), mp(136, 56), m["bridge_end"]]))
            appoint("trader", mp(140, 24), m["yaw_deg"] + (180 if side > 0 else 0), "Directory")
            appoint("traveller", mp(139, 35), m["yaw_deg"] + (180 if side > 0 else 0), "Tickets")
            for fixture in m.get("fixtures", []):
                # A person behind the food cart has their own stand,
                # separate from the service points used by shoppers.
                pid = fixture["part"]
                if pid=="mkst_street_food_synth_cart_3m":
                    x,y,role = 0.,1.48,"trader"
                elif pid=="mkf_tool_workbench_4m":
                    x,y,role = 0.,1.29,"mechanic"
                elif pid=="mkhs_upscale_cocktail_bar_4m":
                    x,y,role = 2.73,.07,"bartender"
                else:
                    continue
                stance = transform(fixture["point"], fixture["yaw"], (x,y,.008))
                quay_personnel.append((role,stance,fixture["yaw"]-88.,fixture["shop"].title()+" street vendor"))
            for j,s in enumerate(m["shops"]):
                if j%2 or "window" not in s:
                    continue
                x = s["window"][0]
                y = 25.+(-1. if s["center"][1]<25. else 1.)*(s["inset"]-1.48)
                lamp(mp(x,y)[:2]+[round(m["origin"][2]+2.54,3)],"market_window",side<0.)
            lamp(mp(136, 49.5)[:2] + [round(m["origin"][2]+3.7, 3)], "market_arch")

    # Append after the pavement residents to preserve their saved identities.
    for person in quay_personnel:
        appoint(*person)
    _embassy_walks(appoint, lamp, hero_walks, spots)
    public_piers(docks,appoint,lamp,hero_walks,spots)
    lamp_part = site["block_part_ids"].index("mkst_tall_civic_streetlamp_7m")
    for i, row in enumerate(site["instances"]):
        if row[0] != lamp_part:
            continue
        center = row[2:5]
        if i % 6 == 0 or math.dist(center, docks[0]["centre"]) < 210.:
            lamp(transform(center, row[5], (0., 0., 5.8)), "street_lamp", i % 4 != 0)
    walks.extend(sidewalk_walks(site, geometry, roads, scene))
    # ASpaceSite samples a fixed small number of paths at regular intervals
    # for strollers. Distribute the arrivals and station circuits through it.
    all_walks = walks + hero_walks
    stride = max(1, len(all_walks)//14)
    # Give the player arriving at Crown Quay a live flow of people at the
    # restaurants, transit gates and the arcade back to the city.
    preferred = ("pier_1", "arrivals_to_west", "arrivals_to_east", "quay_bakery",
                 "quay_customs", "waterfront_gallery", "quay_cantina", "quay_to_seawall",
                 "quay_bazaar", "quay_clinic", "parliament_steps", "ferry_1")
    selected = [path for name in preferred for path in hero_walks if path["name"] == name]
    selected += [path for path in hero_walks if path["name"].startswith("interchange_")][:4]
    positions = {id(path): index for index, path in enumerate(all_walks)}
    for i, path in enumerate(selected[:14]):
        j = stride * i
        k = positions[id(path)]
        positions[id(all_walks[j])] = k
        all_walks[j], all_walks[k] = all_walks[k], all_walks[j]
    site.update(player_spots=spots, npc_spots=staff, walk_paths=all_walks, lights=lights)
