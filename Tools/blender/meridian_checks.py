"""Meridian's checks, by ray casting against the finished meshes: can people walk where they are
meant to (every pad to the concourse, through it and round the plaza; ramps no steeper than they
should be, no riser over 0.2 m, doors wide enough), is every pad clear of everything, are the
strolling loops clear of the collision model, and does the collision model's walkable top agree
with what is drawn.

NODES are points people walk through (f, r, u); EDGES join them; WALK_PATHS are the closed loops
the game's strollers follow (straight from point to point, so a ramp or a flight of stairs is one
leg with its ends at the right heights).

The Combine's lobby has its own loop (LOBBY_WALK): in at the doorway, round the atrium, up the stair,
round the mezzanine and out again. check_net() then asks what the game will ask of the collision
model when it knits the loops and the spots into one net (ASpaceSite::BuildNav and ClearWay)."""

import heapq
import math
import random

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import TOP

T1, T2, T3 = (plan.TERRACES[k]["top"] for k in ("t1", "t2", "t3"))
P1, P2, P3 = plan.PADS
FOOT = plan.SHIP_RAMP_FOOT
SPINE, BACK = -47.4, -41.0          # the promenade's two walks (f)
T1_RAMP_END = 16.0 + (T1 - TOP) / plan.RAMP_SLOPE
T2_RAMP_END = -90.0 + (T2 - TOP) / plan.RAMP_SLOPE
T3_RAMP_END = 84.0 - (T3 - TOP) / plan.RAMP_SLOPE

NODES = {
    # pad 1 and the main terrace
    "pad_1_foot": (P1["centre"][0] + FOOT, 0.0, T1), "t1_north": (-57.0, 0.0, T1), "t1_stairs_top_e": (-54.0, 7.5, T1), "t1_stairs_foot_e": (-51.2, 7.5, TOP),
    "t1_stairs_top_w": (-54.0, -7.5, T1), "t1_stairs_foot_w": (-51.2, -7.5, TOP), "t1_north_e": (-57.0, 14.0, T1), "t1_landing_e": (-52.0, 14.0, T1),
    "t1_ramp_top_e": (-52.0, 16.0, T1), "t1_ramp_foot_e": (-52.0, T1_RAMP_END, TOP), "t1_ramp_out_e": (-52.0, T1_RAMP_END + 1.6, TOP),
    "t1_north_w": (-57.0, -14.0, T1), "t1_landing_w": (-52.0, -14.0, T1), "t1_ramp_top_w": (-52.0, -16.0, T1), "t1_ramp_foot_w": (-52.0, -T1_RAMP_END, TOP),
    "t1_ramp_out_w": (-52.0, -T1_RAMP_END - 1.6, TOP),
    # pad 2
    "pad_2_foot": (P2["centre"][0] + FOOT, P2["centre"][1], T2), "t2_north": (-57.0, P2["centre"][1], T2), "t2_north_w": (-57.0, -92.0, T2), "t2_landing": (-52.0, -92.0, T2),
    "t2_ramp_top": (-52.0, -90.0, T2), "t2_ramp_foot": (-52.0, T2_RAMP_END, TOP), "t2_ramp_out": (-52.0, T2_RAMP_END + 1.6, TOP),
    "t2_stairs_top": (-52.0, -94.0, T2), "t2_stairs_foot": (-52.0, -94.0 - 22 * 0.3, TOP), "t2_stairs_out": (-52.0, -102.6, TOP),
    # pad 3
    "pad_3_foot": (P3["centre"][0] + FOOT, P3["centre"][1], T3), "t3_north": (-57.0, P3["centre"][1], T3), "t3_north_e": (-57.0, 86.0, T3), "t3_landing": (-52.0, 86.0, T3),
    "t3_ramp_top": (-52.0, 84.0, T3), "t3_ramp_foot": (-52.0, T3_RAMP_END, TOP), "t3_ramp_out": (-52.0, T3_RAMP_END - 1.6, TOP),
    "t3_stairs_top": (-52.0, 88.0, T3), "t3_stairs_foot": (-52.0, 88.0 + 14 * 0.3, TOP), "t3_stairs_out": (-52.0, 93.8, TOP),
    # the promenade
    "prom_w3": (SPINE, -102.6, TOP), "prom_w2": (SPINE, T2_RAMP_END + 1.6, TOP), "prom_w1": (SPINE, -T1_RAMP_END - 1.6, TOP), "prom_door_w": (SPINE, -7.5, TOP),
    "prom_door_e": (SPINE, 7.5, TOP), "prom_e1": (SPINE, T1_RAMP_END + 1.6, TOP), "prom_e2": (SPINE, T3_RAMP_END - 1.6, TOP), "prom_e3": (SPINE, 93.8, TOP),
    "bike_bay": (SPINE, 37.75, TOP),
    # the concourse
    "door_w_out": (-39.6, -7.5, TOP), "door_w_in": (-36.9, -7.5, TOP), "door_e_out": (-39.6, 7.5, TOP), "door_e_in": (-36.9, 7.5, TOP),
    "hall_sw": (-33.0, -7.5, TOP), "hall_w": (-25.5, -4.6, TOP), "hall_nw": (-19.0, -4.6, TOP), "hall_se": (-33.0, 7.5, TOP), "hall_e": (-25.5, 7.5, TOP),
    "hall_ne": (-18.5, 7.5, TOP), "hall_n": (-16.0, 0.0, TOP), "portal_in": (-14.4, 0.0, TOP), "portal_out": (-10.2, 0.0, TOP),
    "market_front": (-31.0, -13.6, TOP), "staff_gap_w": (-25.0, -10.0, TOP), "market_staff": (-25.0, -18.0, TOP),
    "bar_gap": (-19.0, -12.6, TOP), "bar_front": (-19.0, -15.4, TOP), "bar_end": (-14.1, -12.9, TOP), "bar_staff": (-14.1, -18.4, TOP),
    "port_front": (-31.0, 13.8, TOP), "staff_gap_e": (-25.3, 12.0, TOP), "staff_e": (-25.3, 17.6, TOP), "yard_front": (-19.3, 14.4, TOP),
    # the plaza
    "plaza_s": (-6.0, 0.0, TOP), "pool_s": (5.0, 0.0, TOP), "pool_w": (20.0, -15.5, TOP), "pool_e": (20.0, 15.5, TOP), "pool_n": (35.0, 0.0, TOP), "plaza_n": (47.0, 0.0, TOP),
    "pool_sw": (9.0, -11.0, TOP), "pool_se": (9.0, 11.0, TOP), "pool_nw": (31.0, -11.0, TOP), "pool_ne": (31.0, 11.0, TOP),
    "avenue_n": (60.5, 0.0, TOP), "hq_door": (62.85, 0.0, TOP),
    "link_nw": (44.0, -41.0, TOP), "link_ne": (44.0, 41.0, TOP), "west_walk": (42.0, -60.2, TOP), "east_walk": (42.0, 60.2, TOP), "avenue_walk_e": (47.2, 60.2, TOP),
    "gate_walk": (47.2, 192.0, TOP),
    "plaza_sw": (-10.2, -18.25, TOP), "plaza_nw": (46.5, -18.25, TOP), "plaza_se": (-10.2, 18.25, TOP), "plaza_ne": (46.5, 18.25, TOP),
    "passage_w_s": (BACK, -30.0, TOP), "passage_w_n": (-10.2, -30.0, TOP), "passage_e_s": (BACK, 28.5, TOP), "passage_e_n": (-10.2, 28.5, TOP),
}
EDGES = [
    ("pad_1_foot", "t1_north", "terrace_1"), ("t1_north", "t1_stairs_top_e", "terrace_1"), ("t1_stairs_top_e", "t1_stairs_foot_e", "stairs_1"),
    ("t1_north", "t1_stairs_top_w", "terrace_1"), ("t1_stairs_top_w", "t1_stairs_foot_w", "stairs_1"),
    ("t1_stairs_foot_e", "prom_door_e", "promenade"), ("t1_stairs_foot_w", "prom_door_w", "promenade"),
    ("t1_north", "t1_north_e", "terrace_1"), ("t1_north_e", "t1_landing_e", "terrace_1"), ("t1_landing_e", "t1_ramp_top_e", "terrace_1"), ("t1_ramp_top_e", "t1_ramp_foot_e", "ramp_1"),
    ("t1_ramp_foot_e", "t1_ramp_out_e", "promenade"), ("t1_ramp_out_e", "prom_e1", "promenade"),
    ("t1_north", "t1_north_w", "terrace_1"), ("t1_north_w", "t1_landing_w", "terrace_1"), ("t1_landing_w", "t1_ramp_top_w", "terrace_1"), ("t1_ramp_top_w", "t1_ramp_foot_w", "ramp_1"),
    ("t1_ramp_foot_w", "t1_ramp_out_w", "promenade"), ("t1_ramp_out_w", "prom_w1", "promenade"),
    ("pad_2_foot", "t2_north", "terrace_2"), ("t2_north", "t2_north_w", "terrace_2"), ("t2_north_w", "t2_landing", "terrace_2"), ("t2_landing", "t2_ramp_top", "terrace_2"),
    ("t2_ramp_top", "t2_ramp_foot", "ramp_2"), ("t2_ramp_foot", "t2_ramp_out", "promenade"), ("t2_ramp_out", "prom_w2", "promenade"),
    ("t2_landing", "t2_stairs_top", "terrace_2"), ("t2_stairs_top", "t2_stairs_foot", "stairs_2"), ("t2_stairs_foot", "t2_stairs_out", "promenade"), ("t2_stairs_out", "prom_w3", "promenade"),
    ("pad_3_foot", "t3_north", "terrace_3"), ("t3_north", "t3_north_e", "terrace_3"), ("t3_north_e", "t3_landing", "terrace_3"), ("t3_landing", "t3_ramp_top", "terrace_3"),
    ("t3_ramp_top", "t3_ramp_foot", "ramp_3"), ("t3_ramp_foot", "t3_ramp_out", "promenade"), ("t3_ramp_out", "prom_e2", "promenade"),
    ("t3_landing", "t3_stairs_top", "terrace_3"), ("t3_stairs_top", "t3_stairs_foot", "stairs_3"), ("t3_stairs_foot", "t3_stairs_out", "promenade"), ("t3_stairs_out", "prom_e3", "promenade"),
    ("prom_w3", "prom_w2", "promenade"), ("prom_w2", "prom_w1", "promenade"), ("prom_w1", "prom_door_w", "promenade"), ("prom_door_w", "prom_door_e", "promenade"),
    ("prom_door_e", "prom_e1", "promenade"), ("prom_e1", "bike_bay", "promenade"), ("bike_bay", "prom_e2", "promenade"), ("prom_e2", "prom_e3", "promenade"),
    ("prom_door_w", "door_w_out", "promenade"), ("door_w_out", "door_w_in", "concourse_doors"), ("prom_door_e", "door_e_out", "promenade"), ("door_e_out", "door_e_in", "concourse_doors"),
    ("door_w_in", "hall_sw", "concourse"), ("hall_sw", "hall_w", "concourse"), ("hall_w", "hall_nw", "concourse"), ("hall_nw", "hall_n", "concourse"),
    ("door_e_in", "hall_se", "concourse"), ("hall_se", "hall_e", "concourse"), ("hall_e", "hall_ne", "concourse"), ("hall_ne", "hall_n", "concourse"),
    ("door_w_in", "door_e_in", "concourse"), ("hall_n", "portal_in", "concourse"), ("portal_in", "portal_out", "concourse_doors"),
    ("hall_sw", "market_front", "concourse"), ("hall_w", "staff_gap_w", "concourse"), ("staff_gap_w", "market_staff", "concourse"),
    ("hall_nw", "bar_gap", "concourse"), ("bar_gap", "bar_front", "concourse"), ("bar_gap", "bar_end", "concourse"), ("bar_end", "bar_staff", "concourse"),
    ("hall_se", "port_front", "concourse"), ("hall_e", "staff_gap_e", "concourse"), ("staff_gap_e", "staff_e", "concourse"), ("hall_ne", "yard_front", "concourse"),
    ("portal_out", "plaza_s", "plaza"), ("plaza_s", "pool_s", "plaza"), ("pool_s", "pool_sw", "plaza"), ("pool_sw", "pool_w", "plaza"), ("pool_s", "pool_se", "plaza"), ("pool_se", "pool_e", "plaza"),
    ("pool_w", "pool_nw", "plaza"), ("pool_nw", "pool_n", "plaza"), ("pool_e", "pool_ne", "plaza"), ("pool_ne", "pool_n", "plaza"), ("pool_n", "plaza_n", "plaza"), ("plaza_n", "avenue_n", "avenue_crossing"), ("avenue_n", "hq_door", "plaza"),
    ("portal_out", "plaza_sw", "plaza"), ("plaza_sw", "plaza_nw", "plaza"), ("plaza_nw", "plaza_n", "plaza"), ("portal_out", "plaza_se", "plaza"), ("plaza_se", "plaza_ne", "plaza"),
    ("plaza_ne", "plaza_n", "plaza"),
    ("plaza_nw", "link_nw", "plaza"), ("link_nw", "west_walk", "street_crossing"), ("plaza_ne", "link_ne", "plaza"), ("link_ne", "east_walk", "street_crossing"),
    ("east_walk", "avenue_walk_e", "street_walks"), ("avenue_walk_e", "gate_walk", "street_walks"),
    ("prom_w1", "passage_w_s", "promenade"), ("passage_w_s", "passage_w_n", "passages"), ("passage_w_n", "plaza_sw", "plaza"),
    ("prom_e1", "passage_e_s", "promenade"), ("passage_e_s", "passage_e_n", "passages"), ("passage_e_n", "plaza_se", "plaza"),
]
# The strollers' loops (f, r, u).
WALK_PATHS = [
    {"name": "promenade", "points": [(SPINE, -98.0, TOP), (SPINE, 98.0, TOP), (BACK, 98.0, TOP), (BACK, -98.0, TOP)]},
    {"name": "concourse_round", "points": [(-36.9, 7.5, TOP), (-18.5, 7.5, TOP), (-16.0, 0.0, TOP), (-19.0, -4.6, TOP), (-29.5, -4.6, TOP), (-33.0, -7.5, TOP), (-36.9, -7.5, TOP)]},
    {"name": "plaza_round", "points": [(-10.2, -18.25, TOP), (46.5, -18.25, TOP), (46.5, 18.25, TOP), (-10.2, 18.25, TOP)]},
    {"name": "pool_round", "points": [(5.0, 0.0, TOP), (9.4, -10.6, TOP), (20.0, -15.0, TOP), (30.6, -10.6, TOP), (35.0, 0.0, TOP), (30.6, 10.6, TOP), (20.0, 15.0, TOP), (9.4, 10.6, TOP)]},
    {"name": "port_round", "points": [(SPINE, T1_RAMP_END + 1.6, TOP), (-52.0, T1_RAMP_END + 1.6, TOP), (-52.0, T1_RAMP_END, TOP), (-52.0, 16.0, T1), (-52.0, 14.0, T1), (-57.0, 14.0, T1),
                                      (-57.0, 3.0, T1), (-54.0, 3.0, T1), (-51.2, 3.0, TOP), (SPINE, 3.0, TOP)]},
    {"name": "through_hall", "points": [(BACK, -7.5, TOP), (-36.9, -7.5, TOP), (-33.0, -7.5, TOP), (-25.5, -4.6, TOP), (-19.0, -4.6, TOP), (-16.0, 0.0, TOP), (-10.2, 0.0, TOP), (-6.0, 0.0, TOP),
                                        (-10.2, 2.0, TOP), (-16.0, 2.0, TOP), (-18.5, 7.5, TOP), (-33.0, 7.5, TOP), (-36.9, 7.5, TOP), (BACK, 7.5, TOP)]},
]
# Each spot hangs off a node: (a word of the spot's note, role) -> (node, points walked after the node; None = straight to the spot).
SPOT_ROUTES = [
    ("baggage tug", "worker", "t1_north_e", None), ("pad 2's gantry", "worker", "t2_north_w", [(-66.0, -92.0, T2), (-66.0, -89.5, T2)]),
    ("looking over pad 3", "mechanic", "t3_north", [(-62.0, 70.0, T3)]),
    ("foot of the main stairs", "guard", "t1_stairs_foot_w", None), ("by the concourse doors", "guard", "door_e_out", None),
    ("promenade bench facing the pads", "traveller", "bike_bay", [(SPINE, 22.0, TOP), (-46.5, 22.0, TOP)]),
    ("west along the promenade", "traveller", "prom_w2", [(SPINE, -68.0, TOP), (-46.5, -68.0, TOP)]),
    ("east service lane", "worker", "bike_bay", [(SPINE, 45.0, TOP)]),
    ("bowser", "worker", "prom_w1", [(SPINE, -43.0, TOP), (-56.0, -43.0, TOP), (-73.4, -43.0, TOP)]),
    ("hangar door", "mechanic", "prom_w1", [(SPINE, -43.0, TOP), (-56.0, -43.0, TOP), (-124.0, -43.0, TOP), (-124.0, -52.0, TOP)]),
    ("control tower", "guard", "bike_bay", [(SPINE, 53.6, TOP), (BACK, 53.6, TOP)]),
    ("Exchange market counter", "trader", "market_staff", [(-30.6, -18.0, TOP)]), ("customer at the market", "traveller", "market_front", None),
    ("behind the lounge bar", "bartender", "bar_staff", None), ("bar stool", "traveller", "bar_front", None),
    ("lounge sofa", "traveller", "hall_nw", [(-19.0, -8.2, TOP)]),
    ("behind the Port Authority", "dock_master", "staff_e", None), ("waiting at the Port Authority", "traveller", "port_front", None),
    ("behind the Shipyard", "mechanic", "staff_e", [(-23.0, 17.35, TOP), (-19.5, 17.35, TOP)]),
    ("facing the pads through", "traveller", "door_w_in", [(-36.9, -3.0, TOP)]), ("bench facing the hall", "traveller", "hall_se", [(-33.0, 3.0, TOP)]),
    ("inside the plaza portal", "guard", "portal_in", None), ("leaning on a column", "traveller", "hall_sw", None), ("reading the movements board", "traveller", "hall_se", None),
    ("porter", "worker", "hall_e", None),
    ("east side of the pool", "traveller", "pool_e", [(20.0, 10.6, TOP)]), ("west side of the pool", "traveller", "pool_w", [(20.0, -10.6, TOP)]), ("head of the plaza", "guard", "plaza_n", None), ("flower beds", "traveller", "plaza_s", None),
    ("information kiosk in the plaza", "traveller", "pool_s", None), ("vendor", "trader", "plaza_se", [(5.0, 18.25, TOP), (5.0, 16.4, TOP)]),
    ("cross the west street", "traveller", "west_walk", None),
    ("east corner of the forecourt", "guard", "hq_door", None), ("parked car", "worker", "west_walk", [(88.0, -60.2, TOP)]),
    ("transit terminal", "traveller", "passage_w_s", [(BACK, -36.0, TOP), (-25.0, -36.0, TOP)]),
    ("cafe table", "traveller", "west_walk", [(62.3, -60.2, TOP), (62.3, -146.88, TOP)]), ("shopkeeper", "trader", "west_walk", [(62.3, -60.2, TOP), (62.3, -138.0, TOP)]),
    ("tower's doors", "guard", "hq_door", None), ("transit shelter", "traveller", "west_walk", [(69.0, -60.2, TOP)]),
    ("inverter house", "worker", "prom_e3", [(-46.0, 100.0, TOP), (-46.0, 118.0, TOP), (-41.0, 118.0, TOP)]),
    ("signals technician", "worker", "prom_w3", [(-46.0, -102.6, TOP), (-46.0, -126.0, TOP), (-50.2, -126.0, TOP)]),
    ("park pavilion", "traveller", "east_walk", [(128.0, 60.2, TOP), (128.0, 108.6, TOP), (130.3, 109.6, TOP), (130.3, 114.3, TOP)]),
    ("ring of lights", "traveller", "west_walk", [(122.0, -60.2, TOP), (122.0, -119.0, TOP)]),
    ("east gate", "guard", "gate_walk", [(51.8, 196.0, TOP)]), ("gate booth", "guard", "gate_walk", [(51.8, 196.0, TOP)]),
]
# The Combine's lobby: its loop (in by the west side of the doorway, out by the east), and the legs that join it to the rest.
LOB = plan.LOBBY
MEZZ = LOB["mezzanine_u"]
STAIR_HEAD = LOB["mezzanine_f"]
STAIR_FOOT = STAIR_HEAD - (LOB["stair_risers"] - 1) * LOB["stair_tread"]
LOBBY_WALK = [
    (54.5, 0.0, TOP),                                                         # on the avenue, 8 m from plaza_round, where the game joins the two
    (62.6, -1.2, TOP), (66.4, -1.2, TOP),                                     # in at the doorway
    (71.3, -9.9, TOP), (73.2, -8.8, TOP), (82.4, -8.8, TOP),                  # past the west lounge and along the exchange counter
    (85.0, -12.2, TOP), (87.6, -8.5, TOP), (87.6, 8.0, TOP),                  # under the gallery, past the lifts
    (84.6, 8.8, TOP), (75.6, 8.8, TOP), (72.7, 9.8, TOP), (72.7, 12.9, TOP),  # back down the east side to the foot of the stair
    (STAIR_FOOT, 12.9, TOP), (STAIR_HEAD, 12.9, MEZZ),                        # up it, by the wall
    (84.6, 12.6, MEZZ), (89.8, 11.0, MEZZ), (89.8, -11.0, MEZZ),              # along the back of the gallery, past the lifts
    (84.6, -12.9, MEZZ), (76.4, -12.9, MEZZ), (76.4, -11.1, MEZZ),            # down the side gallery and back
    (84.6, -11.1, MEZZ), (84.6, 9.4, MEZZ), (84.2, 11.6, MEZZ),               # along the gallery's edge
    (STAIR_HEAD, 11.6, MEZZ), (STAIR_FOOT, 11.6, TOP),                        # down the stair, by the balustrade
    (71.3, 9.9, TOP), (66.4, 1.2, TOP), (62.6, 1.2, TOP),                     # past the east lounge and out
]
WALK_PATHS.append({"name": "combine_lobby", "points": LOBBY_WALK})


def lobby_zone(a, b):
    if a[2] != b[2]:
        return "lobby_stairs"
    if a[2] > 1.0:
        return "lobby_mezzanine"
    if min(a[0], b[0]) < LOB["f"][0] - 4.0:
        return "avenue_crossing"
    return "lobby_door" if min(a[0], b[0]) < LOB["f"][0] < max(a[0], b[0]) else "lobby"


for _i, _p in enumerate(LOBBY_WALK):
    NODES[f"lobby_{_i}"] = _p
for _i in range(len(LOBBY_WALK)):
    _j = (_i + 1) % len(LOBBY_WALK)
    EDGES.append((f"lobby_{_i}", f"lobby_{_j}", lobby_zone(LOBBY_WALK[_i], LOBBY_WALK[_j])))
NODES["lobby_door_in"] = (66.4, 0.0, TOP)
EDGES += [("hq_door", "lobby_door_in", "lobby_door"), ("lobby_door_in", "lobby_2", "lobby"), ("lobby_door_in", "lobby_27", "lobby")]
SPOT_ROUTES += [
    ("clerk behind the reception desk", "worker", "lobby_8", [(84.4, 0.0, TOP)]), ("end of the reception desk", "guard", "lobby_10", [(77.0, 5.6, TOP)]),
    ("broker behind the exchange counter", "trader", "lobby_6", None),
    ("lobby sofa by the west glass", "traveller", "lobby_3", None), ("lobby sofa by the east glass", "traveller", "lobby_26", None),
    ("inside the lobby's doorway", "guard", "lobby_door_in", None), ("leaning on a lobby column", "traveller", "lobby_26", [(70.9, 6.3, TOP)]),
    ("cleaner with a cart", "worker", "lobby_8", None),
    ("sofa on the lobby's mezzanine", "traveller", "lobby_21", [(84.6, -7.0, MEZZ)]),
    ("bench at the end of the side gallery", "traveller", "lobby_20", [(75.2, -10.55, MEZZ), (73.65, -10.55, MEZZ)]),
    ("between the lift doors on the mezzanine", "traveller", "lobby_17", None),
]
DOORS = {
    "combine_lobby_door": ((LOB["f"][0], 0.0), (0, 1, 0)),
    "concourse_south_west": ((plan.CONCOURSE["f"][0], -7.5), (0, 1, 0)), "concourse_south_east": ((plan.CONCOURSE["f"][0], 7.5), (0, 1, 0)),
    "concourse_plaza_portal": ((plan.CONCOURSE["f"][1], 0.0), (0, 1, 0)),
}


class Walker:
    """Measures what people walk on by ray casting against a finished mesh."""

    def __init__(self, obj):
        self.probe = kit.Probe(obj)

    def floor(self, f, r, near):
        distance, _ = self.probe.cast((f, r, near + 1.3), (0, 0, -1), 2.5)
        return None if distance is None else near + 1.3 - distance

    def leg(self, a, b, stats, zone):
        a, b = Vector(a), Vector(b)
        flat = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        length = flat.length
        if length < 1e-6:
            return
        along = flat / length
        side = Vector((-along[1], along[0], 0.0))
        steps = max(1, int(math.ceil(length / 0.05)))
        record = stats.setdefault(zone, {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_side_clearance_m": 99.0, "no_floor_points": 0})
        heights = []
        for i in range(steps + 1):
            t = i / steps
            p = a.lerp(b, t)
            h = self.floor(p[0], p[1], p[2])
            where = [round(p[0], 2), round(p[1], 2)]
            if h is None:
                if p[2] < 0.2:
                    h = 0.0                              # natural ground: the game's own, level at u = 0
                else:
                    record["no_floor_points"] += 1
                    record["no_floor_at"] = where
                    h = p[2]
            heights.append(h)
            up, _ = self.probe.cast((p[0], p[1], h + 0.12), (0, 0, 1), 80.0)
            head = up + 0.12 if up is not None else 99.0
            width, near = 99.0, 99.0
            for rise in (0.35, 1.0, 1.6):
                left, _ = self.probe.cast((p[0], p[1], h + rise), tuple(side), 12.0)
                right, _ = self.probe.cast((p[0], p[1], h + rise), tuple(-side), 12.0)
                left, right = (12.0 if left is None else left), (12.0 if right is None else right)
                width, near = min(width, left + right), min(near, left, right)
            if head < record["min_headroom_m"]:
                record["min_headroom_m"], record["headroom_at"] = round(head, 3), where
            if width < record["min_width_m"]:
                record["min_width_m"], record["width_at"] = round(width, 3), where
            if near < record["min_side_clearance_m"]:
                record["min_side_clearance_m"], record["clearance_at"] = round(near, 3), where
            if i and abs(heights[i] - heights[i - 1]) > record["largest_step_m"]:
                record["largest_step_m"], record["step_at"] = round(abs(heights[i] - heights[i - 1]), 4), where
        span = 10
        for i in range(len(heights) - span):
            slope = math.degrees(math.atan2(abs(heights[i + span] - heights[i]), length * span / steps))
            if slope > record["steepest_slope_deg"]:
                record["steepest_slope_deg"] = round(slope, 2)


def shortest(start, goal):
    graph = {}
    for a, b, _ in EDGES:
        d = math.dist(NODES[a], NODES[b])
        graph.setdefault(a, []).append((b, d))
        graph.setdefault(b, []).append((a, d))
    queue, seen = [(0.0, start, [start])], set()
    while queue:
        cost, node, path = heapq.heappop(queue)
        if node == goal:
            return path, cost
        if node in seen:
            continue
        seen.add(node)
        for other, d in graph.get(node, []):
            if other not in seen:
                heapq.heappush(queue, (cost + d, other, path + [other]))
    return None, None


def merge(a, b):
    if not b:
        return a
    if not a:
        return dict(b)
    out = dict(a)
    for key in ("steepest_slope_deg", "largest_step_m"):
        out[key] = max(a.get(key, 0.0), b.get(key, 0.0))
    for key in ("min_headroom_m", "min_width_m", "min_side_clearance_m"):
        out[key] = min(a.get(key, 99.0), b.get(key, 99.0))
    out["no_floor_points"] = a.get("no_floor_points", 0) + b.get("no_floor_points", 0)
    return out


def door_size(walker, point, across):
    """Clear width and height of a doorway: `point` is in the middle of it, `across` runs along the wall."""
    h = walker.floor(point[0], point[1], TOP) or TOP
    width = 99.0
    for rise in (0.3, 1.0, 1.9, 2.2):
        left, _ = walker.probe.cast((point[0], point[1], h + rise), across, 12.0)
        right, _ = walker.probe.cast((point[0], point[1], h + rise), tuple(-c for c in across), 12.0)
        width = min(width, (left or 12.0) + (right or 12.0))
    height = 99.0
    for offset in (-0.6, 0.0, 0.6):
        up, _ = walker.probe.cast((point[0] + across[0] * offset, point[1] + across[1] * offset, h + 0.1), (0, 0, 1), 30.0)
        height = min(height, (up + 0.1) if up is not None else 99.0)
    return {"clear_width_m": round(width, 2), "clear_height_m": round(height, 2)}


def tidy(record):
    return {k: ("open sky" if v == 99.0 else v) for k, v in record.items()}


def check_walk(obj, spots):
    walker = Walker(obj)
    stats = {}
    for a, b, zone in EDGES:
        walker.leg(NODES[a], NODES[b], stats, zone)
    routes = []
    unmatched = []
    for spot in spots:
        found = next((entry for entry in SPOT_ROUTES if entry[0] in spot["note"] and entry[1] == spot["role"]), None)
        if found is None:
            unmatched.append(spot["note"])
            routes.append({"spot": spot["note"], "role": spot["role"], "error": "no route defined"})
            continue
        _, _, node, last = found
        points = [NODES[node]] + [tuple(p) for p in (last or [])]
        at = spot["point"]
        if spot["pose"] == "sit":                           # a seat hides the floor under itself: walk to just in front of it, or beside it at a table
            fx, fy = spot["facing"][0], spot["facing"][1]
            for dx, dy in ((fx * 0.55, fy * 0.55), (fy * 0.55, -fx * 0.55), (-fy * 0.55, fx * 0.55)):
                at = [spot["point"][0] + dx, spot["point"][1] + dy, spot["point"][2]]
                found_floor = walker.floor(at[0], at[1], at[2])
                if found_floor is not None and abs(found_floor - at[2]) < 0.015:
                    break
        points.append(tuple(at))
        own = {}
        for a, b in zip(points, points[1:]):
            walker.leg(a, b, own, "leg")
        nearest_pad = min(("pad_1_foot", "pad_2_foot", "pad_3_foot"), key=lambda pad: shortest(pad, node)[1] or 1e9)
        path, cost = shortest(nearest_pad, node)
        leg_stats = own.get("leg", {})
        floor = walker.floor(at[0], at[1], at[2])
        up, _ = walker.probe.cast((at[0], at[1], at[2] + 0.3), (0, 0, 1), 80.0)
        routes.append({"spot": spot["note"], "role": spot["role"], "from": nearest_pad, "via": path,
                       "walk_m": round((cost or 0.0) + sum(math.dist(a, b) for a, b in zip(points, points[1:])), 1),
                       "last_leg": {k: v for k, v in tidy(leg_stats).items() if not k.endswith("_at")},
                       "floor_under_spot_u": None if floor is None else round(floor, 3), "floor_matches_point": floor is not None and abs(floor - spot["point"][2]) < 0.015,
                       "clear_above_floor_m": round(up + 0.3, 2) if up is not None else "open sky"})
        stats["to_spots"] = merge(stats.get("to_spots"), leg_stats)
    whole = None
    for zone, record in stats.items():
        if zone != "to_spots":                             # the last few steps to a seat or a counter are reported apart
            whole = merge(whole, record)
    pads_to_hall = {}
    for pad in ("pad_1_foot", "pad_2_foot", "pad_3_foot"):
        path, cost = shortest(pad, "hall_n")
        pads_to_hall[pad] = {"via": path, "walk_m": round(cost, 1)} if path else {"error": "no way"}
    path, cost = shortest("pad_1_foot", "hq_door")
    lobby_path, lobby_cost = shortest("pad_1_foot", "lobby_17")
    doors = {name: door_size(walker, point, across) for name, (point, across) in DOORS.items()}
    ramps = {zone: stats[zone]["steepest_slope_deg"] for zone in stats if zone.startswith("ramp")}
    return {"steepest_slope_deg": whole["steepest_slope_deg"], "largest_step_m": whole["largest_step_m"],
            "min_headroom_m": whole["min_headroom_m"] if whole["min_headroom_m"] < 90 else "open sky", "min_width_m": whole["min_width_m"],
            "min_side_clearance_m": whole["min_side_clearance_m"], "points_with_no_floor": whole.get("no_floor_points", 0),
            "passes": {"risers_0.2_m_or_less": whole["largest_step_m"] <= 0.2, "ramps_1_in_9_or_gentler": all(v <= 6.34 for v in ramps.values()),
                       "doors_1.6_m_or_wider": all(d["clear_width_m"] >= 1.6 for d in doors.values()), "every_pad_reaches_the_concourse": all("via" in v for v in pads_to_hall.values()),
                       "combine_lobby_door_5_m_wide_3.5_m_high": doors["combine_lobby_door"]["clear_width_m"] >= 5.0 and doors["combine_lobby_door"]["clear_height_m"] >= 3.5,
                       "pad_1_reaches_the_lobby_mezzanine": lobby_path is not None,
                       "floor_under_every_leg": whole.get("no_floor_points", 0) == 0, "every_spot_has_a_route": not unmatched,
                       "every_spot_on_its_floor": all(r.get("floor_matches_point", False) for r in routes)},
            "ramp_slopes_deg": ramps, "pads_to_concourse": pads_to_hall, "pad_1_to_combine_door_m": round(cost, 1) if path else None,
            "pad_1_to_lobby_mezzanine_m": round(lobby_cost, 1) if lobby_path else None,
            "lobby_stair": {"rise_m": round(MEZZ - TOP, 3), "run_m": round(STAIR_HEAD - STAIR_FOOT, 3), "pitch_deg": round(math.degrees(math.atan2(MEZZ - TOP, STAIR_HEAD - STAIR_FOOT)), 2),
                            "one_in": round((STAIR_HEAD - STAIR_FOOT) / (MEZZ - TOP), 2), "largest_riser_seen_m": stats.get("lobby_stairs", {}).get("largest_step_m"),
                            "note": "its pitch from the plan (and so of the ramp it collides as); steepest_slope_deg reads a flight steeper than it is, taking two risers in one half-metre"},
            "by_zone": {zone: tidy(record) for zone, record in stats.items()},
            "doorways": doors, "spot_routes": routes,
            "method": "the figures at the top are for the route graph (every pad to the concourse, through it, round the plaza and out along the streets); "
                      "to_spots in by_zone is the last leg to each person's spot, which for a seat ends against the seat. Rays are cast against the visible mesh every 5 cm along each leg: down for the floor, up for headroom, sideways at 0.35, 1.0 and "
                      "1.6 m for the clear width; slope is over half-metre stretches (so a flight of stairs reads as its pitch); a step is the height change between samples"}


def check_paths(collision):
    """Each leg of each strolling loop against the collision model: is there floor under it at the height the stroller
    is carried at, and is it clear by 0.6 m all round?"""
    probe = kit.Probe(collision)
    results = []
    for path in WALK_PATHS:
        points = path["points"]
        tightest, where, worst_gap, missing = 99.0, None, 0.0, 0
        for a, b in zip(points, points[1:] + points[:1]):
            a3, b3 = Vector(a), Vector(b)
            flat = Vector((b3[0] - a3[0], b3[1] - a3[1], 0.0))
            length = flat.length
            along = flat / length
            side = Vector((-along[1], along[0], 0.0))
            count = int(length / 0.1) + 1
            for i in range(count + 1):
                p = a3.lerp(b3, min(1.0, i * 0.1 / length))
                d, _ = probe.cast((p[0], p[1], p[2] + 1.3), (0, 0, -1), 2.5)
                if d is None:
                    missing += 1
                    continue
                h = p[2] + 1.3 - d
                worst_gap = max(worst_gap, abs(h - p[2]))
                for rise in (0.3, 1.0, 1.7):
                    for direction in (side, -side, along, -along, (side + along).normalized(), (side - along).normalized(), (-side + along).normalized(), (-side - along).normalized()):
                        hit, _ = probe.cast((p[0], p[1], max(h, p[2]) + rise), tuple(direction), 3.0)
                        if hit is not None and hit < tightest:
                            tightest, where = hit, [round(p[0], 2), round(p[1], 2)]
        results.append({"name": path["name"], "clearance_m": round(tightest, 2) if tightest < 90 else "more than 3", "tightest_at": where,
                        "largest_gap_between_path_and_floor_m": round(worst_gap, 3), "points_with_no_floor": missing, "clear_by_0.6_m": tightest >= 0.6 and missing == 0})
    return results


def check_pads(obj, collision):
    """Nothing stands on a pad or hangs over it: rays straight up from a grid over each pad, and straight down from the sky."""
    visible, solid = kit.Probe(obj), kit.Probe(collision)
    out = {}
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        h = pad["size"] / 2
        top = plan.TERRACES[pad["terrace"]]["top"]
        lowest, highest, worst_at, count = 999.0, 0.0, None, 0
        steps = int(pad["size"] / 2.0)
        for i in range(steps + 1):
            for j in range(steps + 1):
                f, r = cf - h + pad["size"] * i / steps, cr - h + pad["size"] * j / steps
                count += 1
                for probe in (visible, solid):
                    up, _ = probe.cast((f, r, top + 0.25), (0, 0, 1), 400.0)
                    if up is not None and up + 0.25 < lowest:
                        lowest, worst_at = up + 0.25, [round(f, 1), round(r, 1)]
                    down, _ = probe.cast((f, r, top + 300.0), (0, 0, -1), 320.0)
                    if down is not None:
                        highest = max(highest, top + 300.0 - down - top)
        out[pad["name"]] = {"rays": count, "lowest_thing_over_the_pad_m": "open sky" if lowest > 900 else round(lowest, 2), "at": worst_at,
                            "tallest_thing_on_the_pad_m": round(highest, 3), "clear": lowest > 900 and highest < 0.08}
    return out


def check_collision(obj, collision):
    """Does the collision model's walkable top agree with what is drawn? Points on every slab, terrace and floor,
    a ray down onto each mesh."""
    visible, solid = kit.Probe(obj), kit.Probe(collision)
    rng = random.Random(5)
    worst, worst_at, samples, compared, over = 0.0, None, 0, 0, 0
    blocked_only_in_collision, missing = 0, 0
    for s in kit.SLABS:
        (fa, fb), (ra, rb), top = s["f"], s["r"], s["top"]
        count = max(30, min(1500, int((fb - fa) * (rb - ra) * 0.5)))
        for _ in range(count):
            f, r = rng.uniform(fa + 0.02, fb - 0.02), rng.uniform(ra + 0.02, rb - 0.02)
            samples += 1
            dv, _ = visible.cast((f, r, top + 1.0), (0, 0, -1), 1.3)
            if dv is None or abs((top + 1.0 - dv) - top) > 0.016:
                continue                               # something stands here: not open floor
            dc, _ = solid.cast((f, r, top + 1.0), (0, 0, -1), 1.3)
            if dc is None:
                missing += 1
                continue
            hv, hc = top + 1.0 - dv, top + 1.0 - dc
            if hc > top + 0.03:
                blocked_only_in_collision += 1         # under the box that stands in for a prop
                continue
            compared += 1
            if abs(hv - hc) > worst:
                worst, worst_at = abs(hv - hc), [round(f, 2), round(r, 2)]
            if abs(hv - hc) > 0.012:
                over += 1
    return {"points_sampled": samples, "open_floor_points_compared": compared, "largest_difference_m": round(worst, 4), "largest_difference_at": worst_at,
            "points_over_12_mm": over, "open_floor_with_no_collision_under_it": missing, "open_floor_under_a_prop_collider": blocked_only_in_collision,
            "method": "random points over every slab, terrace and floor; where the visible mesh shows open floor (within 16 mm of the slab top: joints, inlays "
                      "and paint stand 3 to 9 mm proud, and the rims of the pads' edge lights a little more) a ray is cast down onto the collision mesh from the same point and the two heights compared"}


# ----------------------------------------------------------------------------------------------
# The game's own net of walks, tried here first.
# ----------------------------------------------------------------------------------------------

def clear_way(probe, a, b):
    """ASpaceSite::ClearWay, against the collision model: no steeper than 1 in 2, nothing solid on the straight line at
    0.45 m or 1.15 m, and floor within 0.38 m underfoot at every sample (at most 1.2 m apart)."""
    a, b = Vector(a), Vector(b)
    run = (b - a).length
    rise = abs(b[2] - a[2])
    if run < 0.01:
        return True
    if rise > 0.45 and rise > run * 0.5:
        return False
    for high in (0.45, 1.15):
        hit, _ = probe.cast((a[0], a[1], a[2] + high), tuple(b - a), run)
        if hit is not None:
            return False
    steps = min(16, max(2, int(math.ceil(run / 1.2))))
    for step in range(1, steps):
        at = a.lerp(b, step / steps)
        hit, _ = probe.cast((at[0], at[1], at[2] + 1.1), (0, 0, -1), 3.7)
        if hit is not None and abs(1.1 - hit) > 0.38:
            return False
    return True


def check_net(collision, spots):
    """What ASpaceSite::BuildNav will make of the loops and the spots: each loop cut into steps of 5 m or less, loops
    joined wherever two of their points are under 11 m apart with a clear way between them, each spot joined to up to
    two of the ten loop points nearest it. Rays here strike a collider from either side, as the game's do."""
    probe = kit.Probe(collision)
    nodes, path_of = [], []
    for which, path in enumerate(WALK_PATHS):
        points = path["points"]
        for a, b in zip(points, points[1:] + points[:1]):
            a, b = Vector(a), Vector(b)
            steps = max(1, int(math.ceil((b - a).length / 5.0)))
            for step in range(steps):
                nodes.append(a.lerp(b, step / steps))
                path_of.append(which)
    names = [path["name"] for path in WALK_PATHS]
    joined = {name: {} for name in names}
    crossings = 0
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if path_of[i] != path_of[j] and (nodes[i] - nodes[j]).length < 11.0 and clear_way(probe, nodes[i], nodes[j]):
                crossings += 1
                a, b = names[path_of[i]], names[path_of[j]]
                joined[a][b] = joined[a].get(b, 0) + 1
                joined[b][a] = joined[b].get(a, 0) + 1
    seen, queue = {names[0]}, [names[0]]                       # can every loop be reached from the first?
    while queue:
        for other in joined[queue.pop()]:
            if other not in seen:
                seen.add(other)
                queue.append(other)
    (f0, f1), (r0, r1) = LOB["f"], LOB["r"]
    unreached, lobby_spots, lobby_unreached = [], 0, []
    for spot in spots:
        at = Vector(spot["point"])
        near = sorted((k for k in range(len(nodes)) if (nodes[k] - at).length < 32.0), key=lambda k: (nodes[k] - at).length)[:10]
        count = 0
        for k in near:
            if count < 2 and clear_way(probe, at, nodes[k]):
                count += 1
        in_lobby = f0 < at[0] < f1 and r0 < at[1] < r1
        lobby_spots += in_lobby
        if not count:
            unreached.append(spot["note"])
            if in_lobby:
                lobby_unreached.append(spot["note"])
    lobby = joined["combine_lobby"]
    return {"points_on_walks": len(nodes), "crossings": crossings, "walks_joined": {name: sorted(others) for name, others in joined.items()},
            "all_walks_in_one_net": len(seen) == len(names), "spots": len(spots), "spots_reached": len(spots) - len(unreached), "spots_not_reached": unreached,
            "lobby_spots": lobby_spots, "lobby_spots_reached": lobby_spots - len(lobby_unreached),
            "passes": {"lobby_walk_joins_the_plaza": "plaza_round" in lobby, "every_lobby_spot_reached": not lobby_unreached},
            "method": "ASpaceSite::BuildNav and ClearWay worked through against the collision model with rays that strike either side of a collider. "
                      "spots_not_reached lists every spot in the city with no clear straight way to any of the ten walk points nearest it (most stand behind "
                      "a counter or sit on a seat whose collider is higher than the knee: they were so before the lobby was built); the passes are for the lobby"}
